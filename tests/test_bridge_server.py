import importlib.util
import os
import tempfile
import unittest


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = importlib.util.spec_from_file_location(
    "kimodo_bridge_server_test", os.path.join(ROOT, "bridge_server.py")
)
bridge_server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bridge_server)


class OfficialStyleModel:
    def __init__(self):
        self.received = None

    def __call__(
        self,
        prompts,
        num_frames,
        num_denoising_steps,
        multi_prompt=False,
        return_numpy=False,
    ):
        self.received = (prompts, num_frames, num_denoising_steps, multi_prompt, return_numpy)
        return {"ok": True}


class ForkStyleModel:
    def __init__(self):
        self.kwargs = None

    def __call__(self, prompts, num_frames, **kwargs):
        self.kwargs = kwargs
        return {"ok": True}


class BridgeServerTests(unittest.TestCase):
    def test_official_api_omits_unsupported_seeds(self):
        model = OfficialStyleModel()
        result = bridge_server._invoke_model(
            model,
            ["A person walks."],
            [90],
            num_denoising_steps=50,
            multi_prompt=True,
            return_numpy=True,
            seeds=[1],
            constraint_lst=[],
        )
        self.assertEqual(result, {"ok": True})
        self.assertEqual(model.received[2], 50)

    def test_fork_api_keeps_extra_keywords(self):
        model = ForkStyleModel()
        bridge_server._invoke_model(model, ["A person walks."], [90], seeds=[1])
        self.assertEqual(model.kwargs["seeds"], [1])

    def test_persistent_output_is_sanitized_and_collision_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = bridge_server._allocate_output_path(".bvh", "kimodo_", tmp, "walk test")
            self.assertEqual(os.path.basename(first), "walk_test.bvh")
            open(first, "wb").close()
            second = bridge_server._allocate_output_path(".bvh", "kimodo_", tmp, "walk test")
            self.assertEqual(os.path.basename(second), "walk_test_001.bvh")


if __name__ == "__main__":
    unittest.main()
