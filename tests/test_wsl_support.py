import unittest
from unittest.mock import patch
import subprocess

from wsl_support import build_wsl_command, build_wsl_environment, wsl_path


class WSLCommandTests(unittest.TestCase):
    def test_environment_preserves_linux_paths(self):
        env = build_wsl_environment({
            "kimodo_root": "/home/jw900/AI/kimodo",
            "hf_home": "/home/jw900/.cache/huggingface",
            "text_encoder_mode": "local",
            "text_encoder_device": "cpu",
            "offline_mode": True,
        })
        self.assertEqual(env["PYTHONPATH"], "/home/jw900/AI/kimodo")
        self.assertEqual(env["HF_HOME"], "/home/jw900/.cache/huggingface")
        self.assertEqual(env["TEXT_ENCODER_MODE"], "local")
        self.assertEqual(env["TEXT_ENCODER_DEVICE"], "cpu")
        self.assertEqual(env["HF_HUB_OFFLINE"], "1")

    def test_command_uses_argv_without_shell(self):
        command = build_wsl_command(
            "Ubuntu-22.04",
            ["/home/user/.venv/bin/python", "/mnt/c/addon/bridge_server.py"],
            {"TEXT_ENCODER_MODE": "local"},
        )
        self.assertEqual(command[:5], [
            "wsl.exe", "-d", "Ubuntu-22.04", "--exec", "/usr/bin/env"
        ])
        self.assertIn("TEXT_ENCODER_MODE=local", command)
        self.assertEqual(command[-2:], [
            "/home/user/.venv/bin/python", "/mnt/c/addon/bridge_server.py"
        ])

    @patch("wsl_support.subprocess.run")
    def test_path_translation(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, "/mnt/c/addon/bridge.py\n", "")
        self.assertEqual(wsl_path(r"C:\\addon\\bridge.py", "Ubuntu-22.04"), "/mnt/c/addon/bridge.py")
        self.assertEqual(run.call_args.args[0][0:4], [
            "wsl.exe", "-d", "Ubuntu-22.04", "--exec"
        ])


if __name__ == "__main__":
    unittest.main()
