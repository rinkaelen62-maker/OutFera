"""How much memory does a tab use? Pure Python (no Qt), so it can be tested without a window.

A tab shows its page in a Chromium "render process", and that is what we measure.
Chromium may let several tabs of the same site share one process, so the number is for
the whole process; callers also learn how many OTHER tabs share it.
"""
from dataclasses import dataclass
from typing import Optional

try:  # optional: needed on Windows and macOS (Linux works without it)
    import psutil
except Exception:
    psutil = None


@dataclass(frozen=True)
class MemoryReading:
    megabytes: Optional[float]  # None = could not be measured
    shared_with: int = 0        # other tabs that use the same render process


def _read_proc_value(path, key):
    """Value (in kB) of a line like "Pss:   2048 kB" from a /proc file, or None."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith(key):
                    return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return None


def process_memory_mb(pid, proc_root="/proc"):
    """Approximate memory used by one process, in MB, or None if it cannot be measured.

    Linux: PSS, which splits memory shared between processes fairly (closest to "what this
    tab really costs"), then plain RSS. Elsewhere: RSS through psutil, if it is installed.
    """
    if not pid or pid <= 0:
        return None

    kilobytes = _read_proc_value(f"{proc_root}/{pid}/smaps_rollup", "Pss:")
    if kilobytes is None:
        kilobytes = _read_proc_value(f"{proc_root}/{pid}/status", "VmRSS:")
    if kilobytes is not None:
        return kilobytes / 1024.0

    if psutil is not None:
        try:
            return psutil.Process(pid).memory_info().rss / (1024.0 * 1024.0)
        except Exception:
            return None
    return None


def read_tab_memory(render_pid, all_render_pids):
    """render_pid: the tab's render process. all_render_pids: the pid of every open tab
    (including this one), used to tell how many tabs share the process."""
    if not render_pid or render_pid <= 0:
        return MemoryReading(None, 0)
    shared = max(0, sum(1 for pid in all_render_pids if pid == render_pid) - 1)
    return MemoryReading(process_memory_mb(render_pid), shared)