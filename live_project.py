"""File revisions shared by the desktop editor and separate MCP processes."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile, gettempdir
import json
import os


def revision(raw):
    return sha256(raw).hexdigest()


def read_bytes(path):
    try:
        return Path(path).read_bytes()
    except FileNotFoundError:
        return None


def current(path):
    data = read_bytes(path)
    return revision(data) if data is not None else None


@contextmanager
def writing(path, expected):
    # OS locks are released even if a client disconnects mid-request.
    key = revision(os.fsencode(os.path.normcase(str(Path(path).resolve()))))
    with (Path(gettempdir()) / ('ail-' + key + '.lock')).open('a+b') as lock:
        lock.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if current(path) != expected:
            raise ValueError('版本衝突，請先同步或另存副本。Revision changed, read again.')
        yield


def write_canvas(path, document, expected):
    path = Path(path)
    raw = (json.dumps(document, ensure_ascii=False, indent=2)+'\n').encode('utf8')
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(raw)
    try:
        if current(path) != expected:
            raise ValueError('Revision changed, read again.')
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return revision(raw)
