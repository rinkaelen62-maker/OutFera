"""One report per tab: sleep status plus memory. Pure Python (no Qt)."""
from dataclasses import dataclass

from .memory import MemoryReading, read_tab_memory
from .tabs import TabStatus


@dataclass(frozen=True)
class TabReport:
    status: TabStatus
    memory: MemoryReading


def make_tab_report(lifecycle, info, render_pid, all_render_pids):
    """lifecycle: TabLifecycle. info: TabInfo of the tab. render_pid / all_render_pids:
    the render-process ids the UI got from the web engine."""
    return TabReport(
        status=lifecycle.status(info),
        memory=read_tab_memory(render_pid, all_render_pids),
    )