#!/usr/bin/env python
"""Inspect an external Kimodo Python environment and print one JSON result."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path


def _probe_url(url: str) -> tuple[bool, str]:
    if not url:
        return False, "No text encoder URL configured"
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            return response.status < 500, f"HTTP {response.status}"
    except Exception as exc:
        return False, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="Kimodo-SOMA-RP-v1.1")
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()

    result = {
        "ok": False,
        "python": sys.executable,
        "python_version": sys.version.split()[0],
        "model": args.model,
        "device": args.device,
        "warnings": [],
        "errors": [],
    }

    try:
        import kimodo
        from kimodo import load_model  # noqa: F401 - import is the compatibility check

        result["kimodo_path"] = str(Path(kimodo.__file__).resolve())
        result["kimodo_version"] = getattr(kimodo, "__version__", "source checkout")
    except Exception as exc:
        result["errors"].append(f"Cannot import Kimodo: {exc}")

    try:
        import torch

        result["torch_version"] = torch.__version__
        result["cuda_available"] = bool(torch.cuda.is_available())
        if torch.cuda.is_available():
            result["cuda_device"] = torch.cuda.get_device_name(0)
            props = torch.cuda.get_device_properties(0)
            result["cuda_memory_gb"] = round(props.total_memory / (1024 ** 3), 2)
        elif args.device.lower().startswith("cuda"):
            result["errors"].append("CUDA device requested but torch.cuda.is_available() is false")
    except Exception as exc:
        result["errors"].append(f"Cannot import PyTorch: {exc}")

    hf_home = os.environ.get("HF_HOME", "")
    result["hf_home"] = hf_home
    if hf_home:
        repo = args.model if "/" in args.model else f"nvidia/{args.model}"
        model_dir = Path(hf_home) / "hub" / ("models--" + repo.replace("/", "--"))
        result["model_cache"] = str(model_dir)
        result["model_cached"] = model_dir.is_dir()
        if os.environ.get("HF_HUB_OFFLINE") == "1" and not model_dir.is_dir():
            result["errors"].append("Offline mode is enabled but the selected model is not cached")
        elif not model_dir.is_dir():
            result["warnings"].append("Selected model is not present in this HF_HOME and may be downloaded")
    else:
        result["warnings"].append("HF_HOME is not configured; the user-wide Hugging Face cache will be used")

    encoder_mode = os.environ.get("TEXT_ENCODER_MODE", "auto").lower()
    result["text_encoder_mode"] = encoder_mode
    result["text_encoder_device"] = os.environ.get("TEXT_ENCODER_DEVICE", "auto")
    if encoder_mode == "api":
        url = os.environ.get("TEXT_ENCODER_URL", "http://127.0.0.1:9550/")
        reachable, detail = _probe_url(url)
        result["text_encoder_url"] = url
        result["text_encoder_reachable"] = reachable
        result["text_encoder_detail"] = detail
        if not reachable:
            result["warnings"].append(
                "Text encoder API is not reachable; start it before Start Kimodo"
            )

    result["ok"] = not result["errors"]
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
