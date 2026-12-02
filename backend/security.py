"""Security rules that need no Qt, so they can be tested without a window."""
import os
from urllib.parse import urlsplit

LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")

# Engine options that switch off protections the browser engine normally gives you.
RISKY_ENGINE_FLAGS = (
    "--no-sandbox",
    "--disable-web-security",
    "--ignore-certificate-errors",
    "--allow-running-insecure-content",
    "--disable-site-isolation-trials",
    "--disable-features=isolateorigins",
)


def _parts(url):
    try:
        return urlsplit(url or "")
    except ValueError:
        return None


def is_secure_origin(url):
    """May this origin use powerful features (camera, microphone, location)?
    Only HTTPS pages, or pages served from this very computer."""
    parts = _parts(url)
    if parts is None or not parts.hostname:
        return False
    if parts.scheme == "https":
        return True
    return parts.scheme == "http" and parts.hostname in LOCAL_HOSTS


def security_state(url, is_internal=False):
    """How safe is this page's connection?
    Returns "internal" (our own pages), "secure" (HTTPS), "local" (this computer),
    "insecure" (plain HTTP) or "none" (blank or other)."""
    if is_internal:
        return "internal"
    parts = _parts(url)
    if parts is None or not parts.hostname:
        return "none"
    if parts.scheme == "https":
        return "secure"
    if parts.scheme == "http":
        return "local" if parts.hostname in LOCAL_HOSTS else "insecure"
    return "none"


def engine_hardening_warnings(env=None, euid=None):
    """Messages about settings that weaken the browser engine's own protections
    (the sandbox, certificate checks, site isolation). Empty list = all good."""
    env = os.environ if env is None else env
    if euid is None:
        euid = os.geteuid() if hasattr(os, "geteuid") else None

    warnings = []
    flags = env.get("QTWEBENGINE_CHROMIUM_FLAGS", "").lower()
    for flag in RISKY_ENGINE_FLAGS:
        if flag in flags:
            warnings.append(f"Risky engine option in QTWEBENGINE_CHROMIUM_FLAGS: {flag}")
    if env.get("QTWEBENGINE_DISABLE_SANDBOX", "").strip() not in ("", "0"):
        warnings.append("QTWEBENGINE_DISABLE_SANDBOX is set: the browser sandbox is turned off.")
    if euid == 0:
        warnings.append("OutFera is running as root/administrator, which turns the browser sandbox off. "
                        "Run it as a normal user.")
    return warnings