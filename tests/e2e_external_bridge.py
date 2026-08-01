"""End-to-end bridge test against a real external Kimodo installation.

Environment variables (HF_HOME, TEXT_ENCODER_MODE, TEXT_ENCODER_URL, etc.)
must be configured before running this script.
"""

import argparse
import json
import os
import subprocess
import sys
import threading
import time


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="Kimodo-SOMA-RP-v1.1")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--start-only", action="store_true")
    args = parser.parse_args()

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bridge = os.path.join(root, "bridge_server.py")
    proc = subprocess.Popen(
        [sys.executable, bridge, "--model", args.model, "--device", args.device],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=os.environ.copy(),
    )

    def drain_stderr():
        for line in proc.stderr:
            print("[bridge stderr]", line.rstrip(), flush=True)

    threading.Thread(target=drain_stderr, daemon=True).start()

    deadline = time.monotonic() + 420
    ready = False
    while time.monotonic() < deadline:
        raw = proc.stdout.readline()
        if not raw:
            raise RuntimeError(f"Bridge exited before ready: {proc.poll()}")
        msg = json.loads(raw)
        print(msg, flush=True)
        if msg.get("status") == "error":
            raise RuntimeError(msg.get("message"))
        if msg.get("status") == "ready":
            ready = True
            break
    if not ready:
        raise TimeoutError("Bridge did not become ready")

    if args.start_only:
        proc.stdin.write(json.dumps({"cmd": "quit"}) + "\n")
        proc.stdin.flush()
        proc.wait(timeout=30)
        print("KIMODO_BRIDGE_START_ONLY_OK")
        return 0

    request = {
        "cmd": "generate",
        "prompt": "A person walks forward.",
        "duration": 1.0,
        "seed": 42,
        "output_format": "bvh",
        "diffusion_steps": 5,
        "bvh_standard_tpose": True,
        "output_dir": os.path.abspath(args.output_dir),
        "output_name": "e2e_external_v11",
    }
    proc.stdin.write(json.dumps(request) + "\n")
    proc.stdin.flush()

    output_path = ""
    while True:
        raw = proc.stdout.readline()
        if not raw:
            raise RuntimeError(f"Bridge exited during generation: {proc.poll()}")
        msg = json.loads(raw)
        print(msg, flush=True)
        if msg.get("status") == "error":
            raise RuntimeError(msg.get("message"))
        if msg.get("status") == "done":
            output_path = msg.get("path", "")
            break

    proc.stdin.write(json.dumps({"cmd": "quit"}) + "\n")
    proc.stdin.flush()
    proc.wait(timeout=30)

    if not output_path or not os.path.isfile(output_path):
        raise FileNotFoundError(output_path)
    if not output_path.lower().endswith(".bvh"):
        raise RuntimeError(f"Expected BVH, got {output_path}")
    print("KIMODO_BRIDGE_E2E_OK", output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
