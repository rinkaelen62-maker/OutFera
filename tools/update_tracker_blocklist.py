#!/usr/bin/env python3
"""Refresh OutFera's bundled offline subset of EasyPrivacy."""
import ipaddress
import os
import re
import tempfile
from urllib.request import Request, urlopen


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOCKLIST_PATH = os.path.join(ROOT, "backend", "default_blocklist.txt")
SOURCE_URL = "https://easylist.to/easylist/easyprivacy.txt"
BEGIN_ADDITIONS = "# BEGIN OUTFERA ADDITIONS"
END_ADDITIONS = "# END OUTFERA ADDITIONS"

_DOMAIN = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")
_THIRD_PARTY_RULE = re.compile(r"^\|\|([a-z0-9.-]+)\^\$third-party$")


def _valid_domain(value):
    if not _DOMAIN.fullmatch(value):
        return False
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return True
    return False


def parse_easyprivacy(source):
    version = re.search(r"^! Version: (\S+)$", source, re.MULTILINE)
    commit = re.search(r"^! Commit: (\S+)$", source, re.MULTILINE)
    if version is None or commit is None:
        raise ValueError("EasyPrivacy response is missing its version or commit header.")

    domains = set()
    for line in source.splitlines():
        match = _THIRD_PARTY_RULE.fullmatch(line)
        if match and _valid_domain(match.group(1)):
            domains.add(match.group(1))
    if not domains:
        raise ValueError("No compatible third-party domain rules found in EasyPrivacy.")
    return version.group(1), commit.group(1), domains


def extract_outfera_additions(contents):
    lines = contents.splitlines()
    try:
        start = lines.index(BEGIN_ADDITIONS)
        end = lines.index(END_ADDITIONS, start + 1)
    except ValueError as error:
        raise ValueError("Bundled list is missing its OutFera additions section.") from error

    additions = set()
    for line in lines[start + 1:end]:
        domain = line.strip().lower()
        if not _valid_domain(domain):
            raise ValueError(f"Invalid OutFera addition in bundled list: {domain}")
        additions.add(domain)
    return additions


def render_blocklist(version, commit, domains, additions):
    if not additions <= domains:
        raise ValueError("OutFera additions must be included in the bundled domain set.")
    ordinary_domains = sorted(domains - additions)
    extra_domains = sorted(additions)
    lines = [
        "# OutFera bundled third-party tracker domains.",
        "# EasyPrivacy subset: only exact ||domain^$third-party rules are included.",
        f"# Upstream EasyPrivacy version: {version}",
        f"# Upstream commit: {commit}",
        f"# Source: {SOURCE_URL}",
        "# Adapted subset; EasyList authors are credited as the source.",
        "# Dual-licensed by EasyList under GPL-3.0-or-later or CC BY-SA 3.0-or-later.",
        "# License details: https://easylist.to/pages/licence.html",
        "#",
        BEGIN_ADDITIONS,
        *extra_domains,
        END_ADDITIONS,
        *ordinary_domains,
    ]
    return "\n".join(lines) + "\n"


def update_blocklist():
    request = Request(SOURCE_URL, headers={"User-Agent": "OutFera tracker-list updater"})
    with urlopen(request, timeout=30) as response:
        source = response.read().decode("utf-8")

    version, commit, domains = parse_easyprivacy(source)
    with open(BLOCKLIST_PATH, "r", encoding="utf-8") as blocklist:
        current = blocklist.read()
    additions = extract_outfera_additions(current)
    domains.update(additions)
    updated = render_blocklist(version, commit, domains, additions)

    fd, temporary_path = tempfile.mkstemp(dir=os.path.dirname(BLOCKLIST_PATH), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as blocklist:
            blocklist.write(updated)
        os.replace(temporary_path, BLOCKLIST_PATH)
    except OSError:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)
        raise
    print(f"Bundled {len(domains)} domains from EasyPrivacy {version} ({commit[:12]}).")


if __name__ == "__main__":
    update_blocklist()
