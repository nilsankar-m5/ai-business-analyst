"""Current-user DPAPI storage with an explicit in-memory fallback."""

from contextlib import suppress
import ctypes
from ctypes import wintypes
from hmac import compare_digest
import os
from pathlib import Path
from tempfile import mkstemp
from threading import RLock
from typing import Literal

from pydantic import SecretStr, ValidationError

from ai.contracts import Contract, OpenAIConfig


_MAX_BLOB = 16_384
_UI_FORBIDDEN = 0x1


class CredentialError(Exception):
    """Deliberately omits the key, protected data and local file paths."""


class _Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_ubyte))]


class WindowsDPAPI:
    def protect(self, clear: bytes) -> bytes:
        return self._transform(clear, protect=True)

    def unprotect(self, encrypted: bytes) -> bytes:
        return self._transform(encrypted, protect=False)

    @staticmethod
    def _transform(data, *, protect):
        if os.name != "nt":
            raise CredentialError("Current-user credential protection is unavailable on this system.")
        try:
            crypt = ctypes.WinDLL("crypt32", use_last_error=True)
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            function = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
            pointer = ctypes.POINTER(_Blob)
            function.argtypes = [pointer, wintypes.LPCWSTR if protect else ctypes.c_void_p,
                                 pointer, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, pointer]
            function.restype = wintypes.BOOL
            kernel.LocalFree.argtypes = [ctypes.c_void_p]
            kernel.LocalFree.restype = ctypes.c_void_p
        except (AttributeError, OSError):
            raise CredentialError("Current-user credential protection is unavailable.") from None

        buffer = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
        source = _Blob(len(data), buffer)
        output = _Blob()
        try:
            if not function(ctypes.byref(source), None, None, None, None, _UI_FORBIDDEN, ctypes.byref(output)):
                raise CredentialError("Windows could not protect or recover the credential.")
            if not output.data or not 0 < output.size <= _MAX_BLOB:
                raise CredentialError("Credential protection returned an invalid record.")
            return ctypes.string_at(output.data, output.size)
        finally:
            ctypes.memset(buffer, 0, len(data))
            if output.data:
                if not protect:
                    ctypes.memset(output.data, 0, output.size)
                kernel.LocalFree(output.data)


def _restrict_windows_file(path):
    """Keep the encrypted temp file's DACL when it is renamed into place."""
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    address = ctypes.c_void_p
    convert = advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convert.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(address), ctypes.c_void_p]
    convert.restype = wintypes.BOOL
    get_dacl = advapi.GetSecurityDescriptorDacl
    get_dacl.argtypes = [address, ctypes.POINTER(wintypes.BOOL), ctypes.POINTER(address), ctypes.POINTER(wintypes.BOOL)]
    get_dacl.restype = wintypes.BOOL
    set_dacl = advapi.SetNamedSecurityInfoW
    set_dacl.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, address, address, address, address]
    set_dacl.restype = wintypes.DWORD
    kernel.LocalFree.argtypes = [address]
    kernel.LocalFree.restype = address
    descriptor = address()
    if not convert("D:P(A;;FA;;;OW)(A;;FA;;;SY)", 1, ctypes.byref(descriptor), None):
        raise CredentialError("Could not prepare private credential file permissions.")
    try:
        present, defaulted, acl = wintypes.BOOL(), wintypes.BOOL(), address()
        if not get_dacl(descriptor, ctypes.byref(present), ctypes.byref(acl), ctypes.byref(defaulted)) or not present.value or not acl:
            raise CredentialError("Could not read private credential file permissions.")
        file_object, protected_dacl = 1, 0x80000004
        if set_dacl(path, file_object, protected_dacl, None, None, acl, None):
            raise CredentialError("Could not apply private credential file permissions.")
    finally:
        kernel.LocalFree(descriptor)


class CredentialStatus(Contract):
    configured: bool
    mode: Literal["none", "session", "protected", "environment"]
    warning: str | None = None


class CredentialStore:
    """Service-owned store for the OpenAI key. None of its status models contain secrets."""

    def __init__(self, directory: Path, *, protector=None, environment_key: SecretStr | str | None = None):
        self._path = Path(directory) / "openai.dpapi"
        self._protector = WindowsDPAPI() if protector is None else protector
        self._lock = RLock()
        self._session = None
        self._warning = None
        self._environment = self._validate(environment_key) if environment_key is not None else None

    @staticmethod
    def _validate(value):
        try:
            return OpenAIConfig(api_key=value).api_key
        except ValidationError:
            raise CredentialError("Supply a valid OpenAI credential.") from None

    def _read(self):
        try:
            with self._path.open("rb") as stream:
                encrypted = stream.read(_MAX_BLOB + 1)
            if not 0 < len(encrypted) <= _MAX_BLOB:
                raise CredentialError("Invalid protected credential.")
            return self._validate(self._protector.unprotect(encrypted).decode("utf-8"))
        except FileNotFoundError:
            return None
        except (OSError, CredentialError, UnicodeError):
            raise CredentialError("The saved credential could not be recovered. Re-enter it to continue.") from None

    def _resolve(self):
        if self._session is not None:
            return self._session, "session", self._warning
        warning = self._warning
        try:
            saved = self._read()
        except CredentialError as error:
            saved, warning = None, str(error)
        if saved is not None:
            return saved, "protected", warning
        if self._environment is not None:
            return self._environment, "environment", warning
        return None, "none", warning

    def status(self):
        with self._lock:
            value, mode, warning = self._resolve()
            return CredentialStatus(configured=value is not None, mode=mode, warning=warning)

    def _for_provider(self):
        with self._lock:
            return self._resolve()[0]

    def set(self, value, *, remember=False):
        key = self._validate(value)
        with self._lock:
            if not remember:
                self._delete_file()
                self._session = key
                self._warning = "Enter the session credential again after backend restart."
            else:
                try:
                    clear = key.get_secret_value().encode("utf-8")
                    blob = self._protector.protect(clear)
                    if not isinstance(blob, bytes) or not 0 < len(blob) <= _MAX_BLOB:
                        raise CredentialError("Invalid protected credential.")
                    recovered = self._protector.unprotect(blob)
                    if not isinstance(recovered, bytes) or not compare_digest(clear, recovered):
                        raise CredentialError("The replacement credential did not round-trip.")
                    self._replace(blob)
                except (OSError, CredentialError):
                    self._session = key
                    self._warning = (
                        "Protected storage failed. The replacement is session-only. An earlier saved credential "
                        "may be used again after backend restart."
                    )
                else:
                    self._session = None
                    self._warning = None
            return self.status()

    def _replace(self, blob):
        self._path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        descriptor, name = mkstemp(prefix=".credential-", dir=self._path.parent)
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(blob)
                stream.flush()
                os.fsync(stream.fileno())
            if os.name == "nt":
                _restrict_windows_file(name)
            os.replace(name, self._path)
        finally:
            with suppress(FileNotFoundError):
                os.unlink(name)

    def _delete_file(self):
        try:
            self._path.unlink(missing_ok=True)
        except OSError:
            raise CredentialError("The saved credential could not be removed.") from None

    def clear_session(self):
        with self._lock:
            self._session = None
            self._warning = None
            return self.status()

    def forget_after_reset(self):
        with self._lock:
            self._session = self._environment = None
            self._warning = None

    def remove(self):
        with self._lock:
            self._delete_file()
            self._session = self._environment = None
            self._warning = None
            return self.status()
