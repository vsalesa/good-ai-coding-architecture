"""Non-blocking local OS locks on stable file identities.

The file is deliberately retained after release: unlinking a locked inode can
let a second process acquire a different inode at the same path. This is a
cooperative local-process lock, not a distributed lock or security sandbox.
"""
from contextlib import contextmanager
import errno
import os
import stat


class LockBusy(OSError):
    """The OS refused exclusive ownership."""


def _acquire(fd):
    if os.name == "posix":
        import fcntl
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN):
                raise LockBusy("Another process holds the lock") from exc
            raise
    elif os.name == "nt":
        import msvcrt
        os.lseek(fd, 0, os.SEEK_SET)
        try:
            # Locking a byte beyond EOF is supported by the Windows CRT.
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                raise LockBusy("Another process holds the lock") from exc
            raise
    else:
        raise OSError("OS lock implementation unavailable")


def _same_regular_file(path, fd):
    held = os.fstat(fd)
    named = path.lstat()
    if (not stat.S_ISREG(held.st_mode) or not stat.S_ISREG(named.st_mode)
            or held.st_nlink != 1 or named.st_nlink != 1
            or not os.path.samestat(held, named)):
        raise ValueError("Lock path is not a stable regular file")


@contextmanager
def exclusive_file_lock(path, *, create=True):
    """Acquire immediately or fail closed; process death releases ownership."""
    flags = os.O_RDWR | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    # Avoid opening FIFOs/devices where O_NOFOLLOW alone is insufficient.
    try:
        existing = path.lstat()
    except FileNotFoundError:
        if not create:
            raise
    else:
        if not stat.S_ISREG(existing.st_mode) or existing.st_nlink != 1:
            raise ValueError("Invalid lock file")
    fd = os.open(path, flags | (os.O_CREAT if create else 0), 0o600)
    try:
        _same_regular_file(path, fd)
        _acquire(fd)
        _same_regular_file(path, fd)
        yield
    finally:
        # Closing the descriptor releases the OS lock on both supported hosts.
        # Never unlink or truncate a lock file, even when acquisition fails.
        os.close(fd)
