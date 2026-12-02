"""Text for the tooltip shown when you rest the mouse on a tab (UI side, no Qt needed).

Change the wording or layout here without touching the backend. The page title comes from
a website, so it is always escaped before it goes into the tooltip's rich text.
"""
import html
import math

MAX_TITLE_LENGTH = 80


def format_memory(reading):
    if reading.megabytes is None:
        return "RAM: unavailable"
    text = "RAM: under 1 MB" if reading.megabytes < 1 else f"RAM: ≈ {reading.megabytes:.0f} MB"
    if reading.shared_with:
        others = reading.shared_with
        text += f" (process shared with {others} other tab{'s' if others != 1 else ''})"
    return text


def _sleep_in(seconds):
    if seconds < 60:
        return "less than a minute"
    return f"{math.ceil(seconds / 60)} min"


def format_sleep_status(status):
    """Lines describing whether the tab is asleep, and when it will fall asleep."""
    if status.is_asleep:
        return ["Status: Sleeping"]
    lines = ["Status: Active" if status.is_active else "Status: Awake"]
    if status.is_audible:
        lines.append("Playing sound")
    if status.is_active:
        return lines
    if not status.sleep_enabled:
        lines.append("Sleep: off (Performance mode)")
    elif status.seconds_until_sleep is not None:
        lines.append(f"Sleeps in {_sleep_in(status.seconds_until_sleep)}")
    elif status.is_protected:
        lines.append("Protected from sleep")
    return lines


def build_tab_tooltip(title, is_incognito, report):
    """Rich-text tooltip for one tab. report: backend TabReport."""
    heading = ("Incognito · " if is_incognito else "") + (title or "New Tab")
    if len(heading) > MAX_TITLE_LENGTH:
        heading = heading[: MAX_TITLE_LENGTH - 1] + "…"
    lines = [f"<b>{html.escape(heading)}</b>", html.escape(format_memory(report.memory))]
    lines += [html.escape(line) for line in format_sleep_status(report.status)]
    return "<br>".join(lines)