# SPDX-License-Identifier: GPL-3.0-or-later
"""Free-space checks for evidence steps that spill to the run directory."""
from __future__ import annotations

import math
import os
import shutil
from pathlib import Path
from typing import Iterable


class EvidenceDiskError(RuntimeError):
    """Free space is below the estimate for an evidence step."""


_GIB = 1024 ** 3
FLOOR = 512 * 1024 * 1024
MAX_COMPRESSION_CREDIT = 0.5


def conservative_allocation_ratio(
    logical_bytes: int,
    allocated_bytes: int,
    *,
    same_device: bool = True,
    has_sparse_extents: bool = False,
) -> float:
    """Estimate physical allocation, crediting at most 2:1 compression.

    ``st_blocks`` on WSL DrvFs reflects NTFS-compressed allocation. Do not
    infer compression across devices or from sparse files: their future
    pipeline outputs may be ordinary, uncompressed files.
    """
    if logical_bytes <= 0 or not same_device or has_sparse_extents:
        return 1.0
    observed = min(1.0, max(0.0, allocated_bytes / logical_bytes))
    if observed >= 0.95:
        return 1.0
    return max(MAX_COMPRESSION_CREDIT, observed)


def _has_sparse_extents(path: Path, size: int) -> bool | None:
    """Return None when the filesystem cannot confirm the file is dense."""
    if size <= 0:
        return False
    if not hasattr(os, "SEEK_DATA") or not hasattr(os, "SEEK_HOLE"):
        return None
    descriptor = os.open(path, os.O_RDONLY)
    try:
        first_data = os.lseek(descriptor, 0, os.SEEK_DATA)
        first_hole = os.lseek(descriptor, 0, os.SEEK_HOLE)
        return first_data != 0 or first_hole < size
    except OSError:
        return None
    finally:
        os.close(descriptor)


def storage_allocation_ratio(paths: Iterable[str | Path], target_dir: str | Path) -> float:
    """Use measured allocation only for dense inputs on the output device."""
    target_device = Path(target_dir).stat().st_dev
    logical = allocated = 0
    for value in paths:
        path = Path(value)
        try:
            stat = path.stat()
        except OSError:
            return 1.0
        if stat.st_dev != target_device or not stat.st_size:
            return 1.0
        blocks = getattr(stat, "st_blocks", None)
        if blocks is None or _has_sparse_extents(path, stat.st_size) is not False:
            return 1.0
        logical += stat.st_size
        allocated += min(stat.st_size, blocks * 512)
    return conservative_allocation_ratio(logical, allocated)


def scaled_variable_bytes(value: int, ratio: float) -> int:
    """Scale only data-derived space; fixed safety reserves stay intact."""
    return math.ceil(max(0, value) * ratio)


def format_gib(value: int) -> str:
    return f"{value / _GIB:.1f}".replace(".", ",") + " GiB"


def require_free(directory: Path, required: int, step: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(directory).free
    if free < required:
        raise EvidenceDiskError(
            f"Espaço livre insuficiente para {step}. "
            f"Estimativa desta etapa: {format_gib(required)}. "
            f"Espaço livre em {directory}: {format_gib(free)}. "
            "Libere espaço em disco e execute novamente."
        )


def guard_floor(directory: Path, step: str) -> None:
    free = shutil.disk_usage(directory).free
    if free < FLOOR:
        raise EvidenceDiskError(
            f"Espaço livre insuficiente durante {step}. "
            f"Espaço livre em {directory}: {format_gib(free)}. "
            "A etapa foi interrompida antes de encher o disco."
        )


def require_step_space(
    work_dir: Path,
    output_dir: Path,
    work_bytes: int,
    output_bytes: int,
    step: str,
) -> None:
    """Reserve spill space and output space, splitting the check across devices."""
    work_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    same_device = work_dir.stat().st_dev == output_dir.stat().st_dev
    if same_device:
        require_free(work_dir, work_bytes + output_bytes, step)
        return
    require_free(work_dir, work_bytes, step)
    require_free(output_dir, output_bytes, step)
