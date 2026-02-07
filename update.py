from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from typing import Optional, Tuple

from version import (
    APP_EXE_NAME,
    APP_VERSION,
    GITHUB_OWNER,
    GITHUB_REPO,
)


@dataclass(frozen=True)
class UpdateInfo:
    latest_version: str
    download_url: str
    release_title: str
    release_notes: str


def _parse_semver(v: str) -> Tuple[int, int, int]:
    v = v.strip()
    if v.startswith("v"):
        v = v[1:]
    parts = v.split(".")
    if len(parts) != 3:
        raise ValueError(f"Bad version format: {v} (need X.Y.Z)")
    return int(parts[0]), int(parts[1]), int(parts[2])


def is_newer_version(latest: str, current: str) -> bool:
    return _parse_semver(latest) > _parse_semver(current)


def _github_latest_release_api() -> str:
    return f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"


def _http_get_json(url: str) -> dict:
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            # GitHub likes when User-Agent is set
            "User-Agent": f"{APP_EXE_NAME}/{APP_VERSION} ({sys.platform})",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
    return json.loads(raw)


def check_update() -> Optional[UpdateInfo]:
    """Check GitHub Releases for a newer version.

    Expected release/tag format:
      tag: vX.Y.Z (or X.Y.Z)

    Expected asset name in that release:
      {APP_EXE_NAME}-X.Y.Z.exe

    Returns:
      UpdateInfo if a newer version exists, else None.
    """
    data = _http_get_json(_github_latest_release_api())

    tag = (data.get("tag_name") or "").strip()
    if not tag:
        return None

    latest_version = tag[1:] if tag.startswith("v") else tag

    # If latest is not actually newer -> no update.
    if not is_newer_version(latest_version, APP_VERSION):
        return None

    release_title = (data.get("name") or tag).strip()
    release_notes = (data.get("body") or "").strip()

    wanted_asset_name = f"{APP_EXE_NAME}-{latest_version}.exe"
    assets = data.get("assets") or []
    for a in assets:
        if (a.get("name") or "") == wanted_asset_name:
            url = a.get("browser_download_url") or ""
            if url:
                return UpdateInfo(
                    latest_version=latest_version,
                    download_url=url,
                    release_title=release_title,
                    release_notes=release_notes,
                )

    # Release exists and is newer, but the right asset is missing.
    raise RuntimeError(
        "Update found, but release asset is missing.\n\n"
        f"Expected asset name: {wanted_asset_name}\n"
        "Upload the .exe to GitHub Release with EXACTLY this name."
    )


def download_update_exe(download_url: str, latest_version: str) -> str:
    """Download new exe into %TEMP% and return its path."""
    temp_dir = tempfile.gettempdir()
    out_path = os.path.join(temp_dir, f"{APP_EXE_NAME}_{latest_version}_new.exe")

    req = urllib.request.Request(
        download_url,
        headers={"User-Agent": f"{APP_EXE_NAME}/{APP_VERSION}"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=120) as resp, open(out_path, "wb") as f:
        f.write(resp.read())

    return out_path


def sha256_file(path: str) -> str:
    """Compute sha256 for a local file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def get_running_exe_path() -> str:
    """Path to the currently running executable (compiled .exe)."""
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    # dev mode: not a real exe
    return os.path.abspath(sys.argv[0])
