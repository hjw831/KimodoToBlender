"""WSL process and path helpers for Windows-hosted Blender."""

from __future__ import annotations

import os
import subprocess


def _wsl_base(distribution: str) -> list[str]:
    distro = (distribution or "Ubuntu-22.04").strip()
    return ["wsl.exe", "-d", distro, "--exec"]


def wsl_path(path: str, distribution: str, to_windows: bool = False) -> str:
    """Translate one absolute path using the selected WSL distribution."""
    if not path:
        return ""
    cmd = _wsl_base(distribution) + ["wslpath", "-w" if to_windows else "-a", path]
    result = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=15,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "wslpath failed")
    value = result.stdout.strip()
    if not value:
        raise RuntimeError("wslpath returned an empty path")
    return value


def build_wsl_environment(config: dict) -> dict[str, str]:
    """Build only Linux-side environment overrides; paths stay POSIX."""
    env = {
        "PYTHONUTF8": "1",
        "HF_HUB_DISABLE_SYMLINKS_WARNING": "1",
        "TEXT_ENCODER_MODE": str(config.get("text_encoder_mode", "local") or "local").lower(),
        "LOCAL_CACHE": "True" if config.get("local_cache", True) else "False",
    }
    root = str(config.get("kimodo_root", "") or "").strip()
    if root:
        env["PYTHONPATH"] = root
    hf_home = str(config.get("hf_home", "") or "").strip()
    if hf_home:
        env["HF_HOME"] = hf_home
    url = str(config.get("text_encoder_url", "") or "").strip()
    if url:
        env["TEXT_ENCODER_URL"] = url
    device = str(config.get("text_encoder_device", "") or "").strip()
    if device and device.lower() != "auto":
        env["TEXT_ENCODER_DEVICE"] = device
    if config.get("offline_mode", False):
        env.update({
            "TRANSFORMERS_OFFLINE": "1",
            "HF_DATASETS_OFFLINE": "1",
            "HF_HUB_OFFLINE": "1",
        })
    return env


def build_wsl_command(distribution: str, argv: list[str], env: dict[str, str]) -> list[str]:
    """Build an argv-only WSL invocation; no shell quoting is involved."""
    assignments = [f"{key}={value}" for key, value in sorted(env.items())]
    return _wsl_base(distribution) + ["/usr/bin/env", *assignments, *argv]


def to_wsl_path(path: str, distribution: str) -> str:
    if not path:
        return ""
    return wsl_path(os.path.abspath(path), distribution, to_windows=False)


def to_windows_path(path: str, distribution: str) -> str:
    if not path:
        return ""
    return wsl_path(path, distribution, to_windows=True)
