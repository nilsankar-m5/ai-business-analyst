"""Windows process-tree ownership and loopback listener checks."""

import ctypes as c
from ctypes import wintypes as w
import socket
import struct


class BasicLimits(c.Structure):
    _fields_ = [
        ("process_time", c.c_longlong), ("job_time", c.c_longlong),
        ("flags", w.DWORD), ("min_working_set", c.c_size_t), ("max_working_set", c.c_size_t),
        ("active_processes", w.DWORD), ("affinity", c.c_size_t),
        ("priority_class", w.DWORD), ("scheduling_class", w.DWORD),
    ]


class ExtendedLimits(c.Structure):
    _fields_ = [
        ("basic", BasicLimits), ("io_counters", c.c_ulonglong * 6),
        ("memory_limits_and_peaks", c.c_size_t * 4),
    ]


def _function(library, name, result, *arguments):
    function = getattr(library, name)
    function.restype = result
    function.argtypes = arguments
    return function


kernel = c.WinDLL("kernel32", use_last_error=True)
create_job = _function(kernel, "CreateJobObjectW", w.HANDLE, c.c_void_p, w.LPCWSTR)
set_job = _function(kernel, "SetInformationJobObject", w.BOOL, w.HANDLE, c.c_int, c.c_void_p, w.DWORD)
current_process = _function(kernel, "GetCurrentProcess", w.HANDLE)
assign_job = _function(kernel, "AssignProcessToJobObject", w.BOOL, w.HANDLE, w.HANDLE)
open_process = _function(kernel, "OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
is_in_job = _function(kernel, "IsProcessInJob", w.BOOL, w.HANDLE, w.HANDLE, c.POINTER(w.BOOL))
close_handle = _function(kernel, "CloseHandle", w.BOOL, w.HANDLE)
tcp_table = _function(c.WinDLL("iphlpapi"), "GetExtendedTcpTable", w.DWORD,
                      c.c_void_p, c.POINTER(w.DWORD), w.BOOL, w.ULONG, c.c_int, w.ULONG)

JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
TCP_TABLE_OWNER_PID_LISTENER = 3
ERROR_INSUFFICIENT_BUFFER = 122


def own_process_tree():
    """Keep the job handle private to this supervisor for its entire lifetime."""
    job = create_job(None, None)
    if not job:
        raise c.WinError(c.get_last_error())
    limits = ExtendedLimits()
    limits.basic.flags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not set_job(job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, c.byref(limits), c.sizeof(limits)) or not assign_job(
        job, current_process()
    ):
        error = c.WinError(c.get_last_error())
        close_handle(job)
        raise error
    return job


def listener_owners(ports):
    size = w.DWORD()
    rows = None
    for _ in range(4):
        result = tcp_table(rows, c.byref(size), False, socket.AF_INET, TCP_TABLE_OWNER_PID_LISTENER, 0)
        if result == 0:
            break
        if result != ERROR_INSUFFICIENT_BUFFER:
            raise c.WinError(result)
        rows = c.create_string_buffer(size.value)
    else:
        raise OSError("The Windows listener table changed during startup.")

    owners = {}
    count, = struct.unpack_from("<I", rows)
    for _, address, raw_port, _, _, pid in struct.iter_unpack("<6I", rows.raw[4:4 + count * 24]):
        port = socket.ntohs(raw_port & 0xFFFF)
        if port in ports:
            owners.setdefault(port, []).append((socket.inet_ntoa(struct.pack("<I", address)), pid))
    return owners


def owns_pid(job, pid):
    process = open_process(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not process:
        return False
    try:
        member = w.BOOL()
        return bool(is_in_job(process, job, c.byref(member)) and member.value)
    finally:
        close_handle(process)
