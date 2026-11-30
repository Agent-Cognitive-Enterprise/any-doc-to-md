"""Atomically publish a directory only if the destination does not exist."""

import ctypes
import os
import sys
from errno import ENOTSUP
from pathlib import Path


def publish_directory(source: Path, destination: Path) -> None:
    if os.name == "nt":
        os.rename(source, destination)
        return

    libc = ctypes.CDLL(None, use_errno=True)
    source_name, destination_name = os.fsencode(source), os.fsencode(destination)
    if sys.platform == "linux" and hasattr(libc, "renameat2"):
        at_fdcwd, rename_noreplace = -100, 1
        rename = libc.renameat2
        rename.argtypes = [
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_uint,
        ]
        status = rename(
            at_fdcwd, source_name, at_fdcwd, destination_name, rename_noreplace
        )
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        rename_excl = 0x00000004
        rename = libc.renamex_np
        rename.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        status = rename(source_name, destination_name, rename_excl)
    else:
        raise OSError(
            ENOTSUP,
            "Atomic no-replace directory publication is unavailable",
            destination,
        )
    if status != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), destination)
