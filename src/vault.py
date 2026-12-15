from i18n import tr
"""DPAPI (CurrentUser) and atomic local storage."""
import ctypes as c
import os
import json
import tempfile
import hashlib
import msvcrt
from contextlib import contextmanager
from pathlib import Path


class Problem(Exception):
    """Only fixed, safe text belongs in a user-visible error."""


def safe(exc):
    return str(exc) if isinstance(exc, Problem) else tr('generic')


def require(condition, message):
    if not condition:
        raise Problem(message)


class Blob(c.Structure):
    _fields_ = [('size', c.c_uint32), ('data', c.c_void_p)]


def crypt(value, encrypt):
    buf = c.create_string_buffer(value)
    source, target = Blob(len(value), c.addressof(buf)), Blob()
    api = c.windll.crypt32.CryptProtectData if encrypt else c.windll.crypt32.CryptUnprotectData
    require(api(c.byref(source), None, None, None, None, 1, c.byref(target)),
            tr('encrypt'))
    try:
        return c.string_at(target.data, target.size)
    finally:
        c.memset(target.data, 0, target.size)
        c.windll.kernel32.LocalFree(c.c_void_p(target.data))


def read(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_version(path, expected):
    require(read(path) == expected, tr('race'))


def atomic(path, data, expected=...):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".cms-")
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if expected is not ...:
            check_version(path, expected)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


@contextmanager
def exclusive(root):
    root.mkdir(parents=True, exist_ok=True)
    with (root / 'writer.lock').open('a+b') as f:
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise Problem(tr('busy')) from None
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def seal(path, value):
    atomic(path, crypt(json.dumps(value, ensure_ascii=False).encode(), True))


def unseal(path, default=None):
    data = read(path)
    if data is None:
        return default
    try:
        return json.loads(crypt(data, False))
    except Exception:
        raise Problem(tr('corrupt')) from None


def codex_home():
    return Path(os.getenv("CODEX_HOME") or Path.home()/'.codex').resolve()


def data_dir(home):
    return Path(os.environ['LOCALAPPDATA'])/'CodexModelSwitcher'/digest(str(home).lower().encode())[:16]


def pipe_to_codex():
    """Reject interactive and unrelated callers. DPAPI trusts the Windows user."""
    k = c.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.restype = c.c_void_p
    handle = k.OpenProcess(0x1000, False, os.getppid())
    if not handle:
        return False
    try:
        size = c.c_ulong(32768)
        name = c.create_unicode_buffer(size.value)
        if not k.QueryFullProcessImageNameW(c.c_void_p(handle), 0, name, c.byref(size)):
            return False
        path = Path(name.value)
        programs = c.create_unicode_buffer(260)
        if c.windll.shell32.SHGetFolderPathW(None,0x26,None,0,programs)!=0:
            return False
        return (path.name.lower() == "codex.exe" and
                path.parent.parts[-2:] == ("app", "resources") and
                path.parents[2].name.startswith("OpenAI.Codex_") and
                path.parents[2].name.endswith("__2p2nqsd0c76g0") and
                path.parents[3] == Path(programs.value)/'WindowsApps' and
                k.GetFileType(c.c_void_p(msvcrt.get_osfhandle(1))) == 3)
    finally:
        k.CloseHandle(c.c_void_p(handle))
