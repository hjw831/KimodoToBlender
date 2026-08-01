"""Pure-Python configuration helpers shared by Blender and test code.

This module intentionally does not import :mod:`bpy`.  Keeping environment
construction here makes the external-Kimodo integration testable without
starting Blender.
"""

from __future__ import annotations

import os
from pathlib import Path


def normalize_path(value: str) -> str:
    """Expand environment variables and ``~`` in a user supplied path."""
    if not value:
        return ""
    return os.path.abspath(os.path.expandvars(os.path.expanduser(value.strip())))


def build_external_environment(base: dict[str, str], config: dict) -> dict[str, str]:
    """Return an environment suitable for an external Kimodo subprocess.

    ``config`` is a plain dictionary so it can be built from Blender
    properties, a CLI wrapper, or a test.  Empty values are ignored instead of
    overwriting a useful environment inherited from the parent process.
    """
    env = dict(base)
    env["PYTHONUTF8"] = "1"
    env["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

    kimodo_root = normalize_path(config.get("kimodo_root", ""))
    if kimodo_root:
        existing = env.get("PYTHONPATH", "")
        paths = [kimodo_root]
        if existing:
            paths.append(existing)
        env["PYTHONPATH"] = os.pathsep.join(paths)

    hf_home = normalize_path(config.get("hf_home", ""))
    if hf_home:
        env["HF_HOME"] = hf_home

    mode = str(config.get("text_encoder_mode", "auto") or "auto").lower()
    env["TEXT_ENCODER_MODE"] = mode

    encoder_url = str(config.get("text_encoder_url", "") or "").strip()
    if encoder_url:
        env["TEXT_ENCODER_URL"] = encoder_url

    encoder_device = str(config.get("text_encoder_device", "") or "").strip()
    if encoder_device and encoder_device.lower() != "auto":
        env["TEXT_ENCODER_DEVICE"] = encoder_device

    env["LOCAL_CACHE"] = "True" if config.get("local_cache", True) else "False"

    if config.get("offline_mode", False):
        env["TRANSFORMERS_OFFLINE"] = "1"
        env["HF_DATASETS_OFFLINE"] = "1"
        env["HF_HUB_OFFLINE"] = "1"
    else:
        # Do not inherit a global offline flag when the user explicitly wants
        # downloads/fallback access for this bridge.
        for key in ("TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE", "HF_HUB_OFFLINE"):
            env.pop(key, None)

    return env


def model_cache_path(hf_home: str, model_name: str) -> str:
    """Return Hugging Face's on-disk directory for an NVIDIA model name."""
    if not hf_home or not model_name:
        return ""
    repo = model_name if "/" in model_name else f"nvidia/{model_name}"
    folder = "models--" + repo.replace("/", "--")
    return str(Path(normalize_path(hf_home)) / "hub" / folder)
