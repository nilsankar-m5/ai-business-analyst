"""Read-only managed storage inventory and confirmed disposable-cache cleanup."""

from contextlib import ExitStack, contextmanager
import os
from pathlib import Path
import re
from shutil import disk_usage
import stat
from threading import Lock
from time import monotonic, time_ns
from typing import Literal
from uuid import UUID, uuid4

import config
from analytics.contracts import Contract


_AREAS = {
    "originals": ("datasets", "original"), "processed": ("datasets", "processed"),
    "database": ("database",), "reports": ("reports",), "cache": ("cache",), "logs": ("logs",),
}
_DISPOSABLE = ("cache", "disposable")
_CACHE_NAME = re.compile(r"scratch-[0-9a-f]{32}\.tmp\Z")
_DAY_NS = 86_400_000_000_000


class StorageError(ValueError):
    """A sanitized managed-storage error."""


class StorageAmount(Contract):
    bytes: int = 0
    files: int = 0
    skipped: int = 0
    status: Literal["available", "absent", "partial"] = "available"


class StorageOverview(Contract):
    location: str
    areas: dict[str, StorageAmount]
    total_managed_bytes: int
    disk_capacity_bytes: int | None
    disk_free_bytes: int | None


class CachePlan(Contract):
    confirmation_id: UUID
    files: int
    bytes: int
    expires_in_seconds: int = 300


class CacheResult(Contract):
    deleted_files: int
    deleted_bytes: int
    skipped_files: int


def _redirected(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _regular(info):
    return stat.S_ISREG(info.st_mode) and not _redirected(info) and info.st_nlink == 1


@contextmanager
def _open_directory(path, parent=None):
    """Pin Windows directories against rename, or open Unix directories without following links."""
    if os.name == "nt":
        from ctypes import WinDLL, wintypes
        kernel = WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                           wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
        create.restype = wintypes.HANDLE
        close = kernel.CloseHandle
        close.argtypes = (wintypes.HANDLE,)
        close.restype = wintypes.BOOL
        # OPEN_REPARSE_POINT | BACKUP_SEMANTICS; omit FILE_SHARE_DELETE.
        path.lstat()  # Preserve the distinction between an absent and inaccessible path.
        handle = create(str(path), 0, 3, None, 3, 0x02200000, None)
        if handle in (None, wintypes.HANDLE(-1).value):
            raise OSError("Managed directory could not be pinned.")
        try:
            info = path.lstat()
            if _redirected(info) or not stat.S_ISDIR(info.st_mode):
                raise NotADirectoryError("Managed directory is redirected or invalid.")
            yield None
        finally:
            close(handle)
    else:
        fd = os.open(path.name if parent is not None else path,
                     os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        try:
            yield fd
        finally:
            os.close(fd)


@contextmanager
def _directory_chain(path):
    with ExitStack() as stack:
        descriptor = None
        for part in (*reversed(path.parents), path):
            descriptor = stack.enter_context(_open_directory(part, descriptor))
        yield descriptor


def _entries(path, descriptor):
    return os.scandir(path if descriptor is None else descriptor)


def _metadata(path, descriptor, name):
    if descriptor is None:
        return (path / name).lstat()
    return os.stat(name, dir_fd=descriptor, follow_symlinks=False)


def _count(path, descriptor, allowed=None, depth=0):
    size = files = skipped = 0
    try:
        with _entries(path, descriptor) as entries:
            for entry in entries:
                if allowed is not None and entry.name not in allowed:
                    continue
                try:
                    info = _metadata(path, descriptor, entry.name)
                    if _regular(info):
                        size += info.st_size
                        files += 1
                    elif stat.S_ISDIR(info.st_mode) and not _redirected(info) and allowed is None and depth < 32:
                        child = path / entry.name
                        with _open_directory(child, descriptor) as nested:
                            child_size, child_files, child_skipped = _count(child, nested, depth=depth + 1)
                        size += child_size
                        files += child_files
                        skipped += child_skipped
                    else:
                        skipped += 1
                except OSError:
                    skipped += 1
    except OSError:
        skipped += 1
    return size, files, skipped


def _fingerprint(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


class ManagedStorage:
    def __init__(self, *, root=None, database_name=None, clock=monotonic, wall_clock=time_ns):
        self.root = Path(os.path.abspath(root if root is not None else config.STORAGE_DIR))
        name = config.DATABASE_PATH.name if database_name is None else database_name
        if Path(name).name != name or not re.fullmatch(r"[A-Za-z0-9_.-]+\.(?:db|sqlite|sqlite3)", name):
            raise StorageError("The configured database filename is invalid.")
        self.database_files = {name, *[f"{name}-{suffix}" for suffix in ("wal", "shm", "journal")]}
        self.clock, self.wall_clock = clock, wall_clock
        self._lock = Lock()
        self._plan = None

    def overview(self):
        amounts = {}
        for name, parts in _AREAS.items():
            path = self.root.joinpath(*parts)
            try:
                with _directory_chain(path) as descriptor:
                    size, files, skipped = _count(path, descriptor, self.database_files if name == "database" else None)
                amounts[name] = StorageAmount(bytes=size, files=files, skipped=skipped,
                                              status="partial" if skipped else "available")
            except FileNotFoundError:
                amounts[name] = StorageAmount(status="absent")
            except OSError:
                amounts[name] = StorageAmount(status="partial", skipped=1)
        try:
            with _directory_chain(self.root) as descriptor:
                usage = disk_usage(descriptor if descriptor is not None else self.root)
        except (OSError, TypeError):
            usage = None
        return StorageOverview(location=str(self.root), areas=amounts,
                               total_managed_bytes=sum(item.bytes for item in amounts.values()),
                               disk_capacity_bytes=usage.total if usage else None,
                               disk_free_bytes=usage.free if usage else None)

    def preview_cleanup(self):
        with self._lock:
            path = self.root.joinpath(*_DISPOSABLE)
            entries = {}
            cutoff = self.wall_clock() - _DAY_NS
            try:
                with _directory_chain(path) as descriptor, _entries(path, descriptor) as candidates:
                    for entry in candidates:
                        if len(entries) >= 1000:
                            break
                        if not _CACHE_NAME.fullmatch(entry.name):
                            continue
                        try:
                            info = _metadata(path, descriptor, entry.name)
                        except OSError:
                            continue
                        if _regular(info) and info.st_mtime_ns <= cutoff:
                            entries[entry.name] = _fingerprint(info)
            except FileNotFoundError:
                pass
            except OSError:
                self._plan = None
                raise StorageError("The disposable cache directory is unavailable or unsafe.") from None
            plan = CachePlan(confirmation_id=uuid4(), files=len(entries),
                             bytes=sum(item[2] for item in entries.values()))
            self._plan = (plan.confirmation_id, self.clock() + plan.expires_in_seconds, entries)
            return plan

    def cleanup(self, confirmation_id: UUID, *, confirmed: bool):
        with self._lock:
            if confirmed is not True or not self._plan or self._plan[0] != confirmation_id:
                raise StorageError("Confirm the active cache cleanup preview before deleting files.")
            _, expires, entries = self._plan
            self._plan = None
            if self.clock() >= expires:
                raise StorageError("The cache cleanup preview expired.")
            if not entries:
                return CacheResult(deleted_files=0, deleted_bytes=0, skipped_files=0)
            path = self.root.joinpath(*_DISPOSABLE)
            size = files = 0
            try:
                with _directory_chain(path) as descriptor:
                    for name, expected in entries.items():
                        try:
                            actual = _metadata(path, descriptor, name)
                            if not _regular(actual) or _fingerprint(actual) != expected:
                                continue
                            if descriptor is None:
                                (path / name).unlink()
                            else:
                                os.unlink(name, dir_fd=descriptor)
                            size += actual.st_size
                            files += 1
                        except OSError:
                            continue
            except OSError:
                pass
            return CacheResult(deleted_files=files, deleted_bytes=size, skipped_files=len(entries) - files)
