"""Owner-only POSIX stores for macOS/Linux command-line use."""
import os
from pathlib import Path
import stat


def check_private(path):
    path = Path(path)
    return (os.name == 'posix' and path.exists() and not path.is_symlink()
            and path.stat().st_uid == os.getuid()
            and stat.S_IMODE(path.stat().st_mode) & 0o077 == 0)


def private_directory(path):
    path = Path(path)
    if os.name != 'posix':
        raise OSError('Use macOS or Linux; native Windows is not supported')
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not check_private(path):
        raise OSError('Choose an owner-only directory (mode 700); existing permissions were not changed')
    return path
