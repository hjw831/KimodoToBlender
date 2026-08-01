import os
import tempfile
import unittest


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in os.sys.path:
    os.sys.path.insert(0, ROOT)

from bridge_config import build_external_environment, model_cache_path  # noqa: E402


class BridgeConfigTests(unittest.TestCase):
    def test_external_api_environment_is_explicit(self):
        env = build_external_environment(
            {"PATH": "base", "HF_HUB_OFFLINE": "1"},
            {
                "kimodo_root": ROOT,
                "hf_home": os.path.join(ROOT, ".cache"),
                "text_encoder_mode": "api",
                "text_encoder_url": "http://127.0.0.1:9550/",
                "text_encoder_device": "cpu",
                "local_cache": True,
                "offline_mode": False,
            },
        )
        self.assertEqual(env["TEXT_ENCODER_MODE"], "api")
        self.assertEqual(env["TEXT_ENCODER_DEVICE"], "cpu")
        self.assertEqual(env["LOCAL_CACHE"], "True")
        self.assertTrue(env["PYTHONPATH"].startswith(os.path.abspath(ROOT)))
        self.assertNotIn("HF_HUB_OFFLINE", env)

    def test_offline_mode_sets_all_guards(self):
        env = build_external_environment({}, {"offline_mode": True})
        self.assertEqual(env["HF_HUB_OFFLINE"], "1")
        self.assertEqual(env["TRANSFORMERS_OFFLINE"], "1")
        self.assertEqual(env["HF_DATASETS_OFFLINE"], "1")

    def test_model_cache_path_matches_hugging_face_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = model_cache_path(tmp, "Kimodo-SOMA-RP-v1.1")
            self.assertTrue(path.endswith("hub" + os.sep + "models--nvidia--Kimodo-SOMA-RP-v1.1"))


if __name__ == "__main__":
    unittest.main()
