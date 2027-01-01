from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import os
from pathlib import Path
from typing import Callable
from uuid import uuid4


def fsync_file(path: Path) -> None:
    """Durably flush one regular file."""

    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def fsync_directory(path: Path) -> None:
    """Durably flush directory entry changes."""

    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


@contextmanager
def stage_atomic_write(
    path: Path,
    writer: Callable[[Path], None],
) -> Iterator[Path]:
    """Stage durable bytes and replace the destination only after the caller succeeds."""

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp.{os.getpid()}.{uuid4().hex}")
    try:
        writer(tmp)
        fsync_file(tmp)
        yield tmp
        os.replace(tmp, path)
        fsync_directory(path.parent)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def write_atomic(path: Path, writer: Callable[[Path], None]) -> None:
    with stage_atomic_write(path, writer):
        pass


def write_once_atomic(path: Path, writer: Callable[[Path], None]) -> None:
    """Atomically publish complete bytes without ever replacing an existing path."""

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp.{os.getpid()}.{uuid4().hex}")
    try:
        writer(tmp)
        fsync_file(tmp)
        os.link(tmp, path)
        fsync_directory(path.parent)
    finally:
        tmp.unlink(missing_ok=True)
