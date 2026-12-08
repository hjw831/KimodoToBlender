# Kimodo Blender Bridge

Generate, constrain, import, retarget and bake NVIDIA Kimodo motion without
leaving Blender.

Kimodo Blender Bridge is a community Blender add-on. It is not an official
NVIDIA product and does not redistribute NVIDIA model weights. Kimodo itself is
provided by NVIDIA under its own code and model licenses.

- **This repository is a derivative:** maintained by Dershine, based on the
  original *Kimodo Blender Bridge* by Lewdineer and contributors (upstream base
  commit `7cc06bfa1b9217f700d7be97a1ee36550e3e4cb0`). See
  [NOTICE](NOTICE) for attribution, scope of modifications, and license notes.
- Upstream Kimodo: <https://github.com/nv-tlabs/kimodo>
- Kimodo documentation: <https://research.nvidia.com/labs/sil/projects/kimodo/docs/>
- This derivative: <https://github.com/Dershine/KimodoToBlender>
- Original add-on: <https://github.com/lewdineer/Kimodo_Blender_Bridge>

## What the add-on does

- Runs Kimodo in an external Python process, keeping Blender's Python clean.
- Uses an existing NVIDIA Kimodo checkout, venv or conda environment.
- Supports an external CPU text encoder for GPUs with limited VRAM.
- Generates single motions or continuous multi-prompt sequences.
- Imports SOMA BVH at the correct centimeter-to-meter scale.
- Authors root, hand, foot and full-body constraints in the Blender viewport.
- Auto-matches source and target bones, applies retarget constraints and bakes.
- Saves reusable bone-map presets.
- Keeps generated BVH/NPZ files in a configurable project directory.

```text
Blender 4.2+
    │
    │ JSON over stdin/stdout
    ▼
bridge_server.py ───── external Kimodo Python environment
    │                         │
    │                         ├── Kimodo motion model on CUDA
    │                         └── local encoder or HTTP encoder API
    ▼
SOMA BVH → Kimodo_Source → retarget → bake → FBX / game engine
```

## Requirements

| Component | Requirement |
|---|---|
| Blender | 4.2 or newer; tested with Blender 4.5 LTS |
| Kimodo Python | Python 3.10–3.12 recommended by Kimodo |
| GPU | NVIDIA CUDA GPU |
| VRAM | 8 GB works with an external CPU text encoder; more is recommended |
| Disk | Enough space for the selected Kimodo and Llama/LLM2Vec weights |
| Hugging Face | Access to the gated Meta Llama model used by Kimodo |

Kimodo always generates at 30 FPS. The add-on warns when the Blender scene is
using another frame rate.

## Installation

### 1. Install NVIDIA Kimodo separately

Follow NVIDIA's installation instructions first and verify that generation
works from its CLI. The add-on intentionally does not require Kimodo to live
inside the Blender installation.

A typical checkout looks like:

```text
Kimodo/
├── .venv/
│   └── Scripts/python.exe       # Windows
├── kimodo/
├── .cache/huggingface/
└── outputs/
```

On Linux/macOS the venv Python is normally `.venv/bin/python`.

Complete Hugging Face access approval and log in from the Kimodo environment:

```bash
hf auth login
hf auth whoami
```

Do not paste a Hugging Face token into a `.blend` file. The bridge uses the
authentication and `HF_HOME` belonging to the selected external environment.

### 2. Install this Blender add-on

1. Download this repository as ZIP, or create a ZIP whose top-level folder is
   `Kimodo_Blender_Bridge`.
2. Open Blender.
3. Choose **Edit → Preferences → Add-ons → Install from Disk…**.
4. Select the ZIP.
5. Enable **Kimodo Blender Bridge**.
6. Open a 3D Viewport and press `N`.
7. Select the **Kimodo** tab.

Blender 4.2+ can also install the repository as an Extension because it contains
`blender_manifest.toml`.

### 3. Select External mode

In **Kimodo → Connection**:

1. Select **External**.
2. Set **Kimodo Python / venv** to the Python executable from the environment
   where `import kimodo` works.
3. Optionally set **Kimodo source root** when using a source checkout that was
   not installed into the venv. It is prepended to `PYTHONPATH`.
4. Set the Hugging Face cache directory if the models are not stored in the
   user-wide default cache.
5. Enter the model registry name.
6. Choose text-encoder and device settings.
7. Click **Validate Environment**.
8. Read the summary in the panel. The full JSON report is printed to
   **Window → Toggle System Console** on Windows.

## External configuration reference

### Kimodo Python / venv

Accepted values include:

- an exact Python executable;
- a venv directory containing `Scripts/python.exe` or `bin/python`;
- a conda environment directory containing `python.exe`.

Examples:

```text
D:\AI\Kimodo\.venv\Scripts\python.exe
/home/user/kimodo/.venv/bin/python
```

Blender's embedded Python does not need PyTorch. The add-on launches
`bridge_server.py` with this external Python and communicates using newline-
delimited JSON.

### Kimodo Root

Set this when the selected environment uses an NVIDIA source checkout without a
normal package installation:

```text
D:\AI\Kimodo
```

The bridge adds the directory to `PYTHONPATH`; it does not modify the venv.

### Hugging Face cache (`HF_HOME`)

Set this to the same cache used by the Kimodo CLI:

```text
D:\AI\Kimodo\.cache\huggingface
```

**Prefer Local Cache** sets Kimodo's `LOCAL_CACHE=True` hint. **Strict Offline
Mode** additionally sets the Hugging Face/Transformers offline flags. Do not
enable strict offline mode until every required model is already cached.

### Model

The model field accepts any model name registered by the selected Kimodo
installation. For Blender/BVH workflows use a SOMA model, for example:

```text
Kimodo-SOMA-RP-v1.1
```

SMPL-X and G1 models do not provide the same SOMA BVH workflow. The bridge falls
back to NPZ when the selected skeleton cannot be exported as SOMA BVH.

### Compute Device

Normally:

```text
cuda:0
```

The environment validator checks whether the selected PyTorch build can see
CUDA and reports the GPU name and total VRAM.

## Text encoder modes

Kimodo's Llama/LLM2Vec text encoder is the largest memory consumer. Choose the
mode that matches the workstation.

### External API — recommended for 8 GB GPUs

Run `kimodo_textencoder` on CPU outside Blender, then connect the add-on to it.

Windows example:

```bat
set "HF_HOME=D:\AI\Kimodo\.cache\huggingface"
set "TEXT_ENCODER_DEVICE=cpu"
set "TEXT_ENCODER_MODE=local"
D:\AI\Kimodo\.venv\Scripts\kimodo_textencoder.exe
```

Configure Blender:

```text
Text Encoder: External API
Encoder URL:  http://127.0.0.1:9550/
Compute Device: cuda:0
```

The validator treats an unreachable encoder as a warning so the rest of the
environment can still be inspected, but generation will not work until the
service is running.

When API mode is active, the add-on does not import Kimodo Demo/Viser memory-
manager modules and does not load Llama on the motion GPU.

### Local

Use Local only when the GPU/RAM configuration can load both the motion model
and text encoder in the same bridge process. **Enable Memory Offload** is
available for Kimodo variants that provide the optional Demo memory manager.
Official installations without those optional Demo dependencies continue
without the offload extension.

### Auto

Auto delegates the choice to the installed Kimodo version. Explicit API or
Local mode is more predictable for production workstations.

## Validated Windows configuration example

This project layout is a concrete example, not a hard-coded requirement:

```text
Blender:            D:\Application\Blender\Blender 4.5\blender.exe
Kimodo root:        D:\Application\Kimodo
Kimodo Python:      D:\Application\Kimodo\.venv\Scripts\python.exe
HF_HOME:            D:\Application\Kimodo\.cache\huggingface
Model:              Kimodo-SOMA-RP-v1.1
Compute device:     cuda:0
Text encoder mode:  External API
Text encoder URL:   http://127.0.0.1:9550/
Text encoder device: CPU
```

This arrangement keeps the text encoder in system RAM while the Kimodo motion
model runs on the NVIDIA GPU.

## Generating a motion

### Start the bridge

1. Start the external text encoder first when using API mode.
2. Click **Validate Environment**.
3. Click **Start Kimodo**.
4. Wait for the status to become `Ready`.

The model loads once and remains resident until **Stop Kimodo**, Blender exit,
or add-on disable. Starting the bridge does not start the external text encoder.

### Quick Generate

1. Expand **Quick Generate**.
2. Enter an English prompt such as:

   ```text
   A person walks forward cautiously while looking around.
   ```

3. Choose a duration from 1–10 seconds.
4. Set a seed mode:
   - Fixed repeats the same seed.
   - Increment/Decrement steps after each successful generation.
   - Random records the actual generated seed so it can be locked later.
5. Choose diffusion steps. Use 30–50 for previews and 100 for final candidates.
6. Select BVH and keep **Use Standard T-Pose** enabled for retargeting.
7. Choose an output directory and base name.
8. Click **Generate Motion**.

The imported armature is named `Kimodo_Source`. SOMA BVH uses centimeters; the
add-on imports it with `global_scale=0.01`, `-Z` forward and `Y` up.

### Persistent output

With **Keep Generated Files** enabled, files are written outside the system
temporary directory. The default is:

```text
//kimodo_generated
```

`//` means relative to the saved `.blend`. The bridge appends the seed and a
collision counter instead of overwriting an existing asset:

```text
kimodo_motion_seed42.bvh
kimodo_motion_seed42_001.bvh
```

Disable **Keep Generated Files** only for disposable previews. A generated
Action remains in the `.blend`, but temporary source files may later disappear.

## Multi-segment generation

1. Set the Blender scene to 30 FPS.
2. Expand **Motion Segments**.
3. Click **Add** for every motion segment.
4. Enter one self-contained prompt per segment.
5. Set each segment's end frame and seed mode.
6. Set Transition Frames, diffusion steps and output settings.
7. Click **Generate Motion**.

The add-on sends all enabled segments in one Kimodo call with smooth transition
frames. Version 2.0 inspects the selected model's call signature: fork-specific
arguments such as per-segment `seeds` are used only when supported. Official
NVIDIA versions that accept only a single seed use the first resolved seed.

## Motion constraints

The **Motion Constraints** panel can author:

| Constraint | Blender representation |
|---|---|
| Root XZ / waypoint | Empty or sampled Curve position |
| Full body | Posed reference armature |
| Left/right hand | Empty at the wrist target |
| Left/right foot | Empty at the foot/heel target |

Typical workflow:

1. Set the timeline to the desired constraint frame.
2. Position the 3D cursor, Empty or reference armature.
3. Add the constraint type.
4. Keep constraints sparse; avoid adding a target on every frame.
5. Preview the generated JSON when diagnosing coordinates.
6. Generate again.

**Auto-Canonicalize** moves the earliest root waypoint to Kimodo's origin. This
allows paths to be authored anywhere in the Blender scene.

## Retargeting and baking

1. Generate or import a SOMA BVH.
2. Open **Retarget**.
3. Set Source to `Kimodo_Source`.
4. Set Target to the character armature.
5. Click **Auto-Match Bones**.
6. Review every important mapping. Fuzzy matching is a starting point, not a
   guarantee for Rigify controls, UE Manny, custom control rigs or unusual axes.
7. Choose Copy Rotation, Copy Transforms or Child Of per bone.
8. Apply constraints and preview the result.
9. Set the bake frame range.
10. Click **Bake & Remove Constraints**.

Save a bone-map preset after a rig is verified. Reuse that preset for later
Kimodo actions targeting the same character.

If the character twists, first verify matching rest poses, facing direction,
object scale and bone axes. Applying object scale to an already rigged character
can be destructive; test on a copy.

## Blender to Unreal Engine

Recommended pipeline:

```text
Kimodo SOMA motion
  → Kimodo_Source in Blender
  → retarget to the actual game armature
  → bake target Action
  → export target armature FBX
  → import animation using the existing UE Skeleton
```

Prefer exporting the retargeted game armature. Exporting the SOMA source directly
requires a separate UE IK Retargeter workflow.

## Managed installation mode

The legacy managed installer remains available for users who do not have a
Kimodo environment. Select **Managed** in Connection to expose it.

The managed path may install an Aero-Ex Kimodo fork, a separate PyTorch build
and duplicate model files under its own venv. It is intentionally not the
default in version 2.0. Existing NVIDIA Kimodo users should use External mode.

## Troubleshooting

### Environment validation cannot import Kimodo

- Confirm the selected file is the external venv's Python, not Blender's Python.
- Run `<python> -c "import kimodo; print(kimodo.__file__)"` in a terminal.
- If using a source checkout, set **Kimodo Root**.

### Text encoder API is unreachable

- Start `kimodo_textencoder` before **Start Kimodo**.
- Confirm the URL, normally `http://127.0.0.1:9550/`.
- Check that another process is not occupying port 9550.
- The text-encoder process and bridge must use compatible Kimodo/model files.

### CUDA out of memory

- Use External API mode with the encoder on CPU.
- Close UE, other AI tools and GPU-heavy applications.
- Generate a shorter motion.
- Avoid Local text-encoder mode on an 8 GB GPU.

### Model is downloaded again

- Set **HF_HOME** to the cache used by the working Kimodo CLI.
- Confirm it contains `hub/models--nvidia--<model-name>`.
- Do not enable strict offline mode until validation reports the model cached.

### Multi-segment generation reports an unexpected keyword

Version 2.0 filters unsupported model-call arguments. Confirm Blender is loading
the current add-on copy and restart Blender after updating the add-on.

### The imported armature is 100 times too large

Use the add-on's Import command. It imports Kimodo SOMA BVH with scale `0.01`.
For manual Blender import use Scale `0.01`, Forward `-Z`, Up `Y`.

### `zero length bone` warnings

SOMA end markers for eyes, jaw, fingertips and toes can produce these Blender
warnings. They do not normally prevent the main armature or animation import.

### Full diagnostics

On Windows open **Window → Toggle System Console**. Bridge stderr is prefixed
with `[Kimodo Bridge]`; environment reports are prefixed with
`[Kimodo Environment]`.

## Development

The add-on intentionally separates Blender code from external-process code:

| File | Responsibility |
|---|---|
| `properties.py` | Blender scene and preference properties |
| `panels.py` | N-panel user interface |
| `operators.py` | Blender operations and modal jobs |
| `subprocess_client.py` | Process lifecycle and JSON bridge client |
| `bridge_server.py` | Runs inside external Kimodo Python |
| `bridge_config.py` | Pure-Python environment construction |
| `environment_probe.py` | External environment diagnostics |
| `constraints.py` | Blender markers to Kimodo constraints |
| `retarget.py` | Mapping, constraints and bake |
| `setup_operator.py` | Optional legacy managed installer |

Run pure-Python tests from the repository root:

```bash
python -m unittest discover -s tests -v
```

Blender registration smoke test:

```bash
blender --background --python tests/blender_smoke.py
```

Test external integration against both official NVIDIA Kimodo and any supported
fork. Compatibility code should inspect capabilities instead of comparing
version strings.

## Packaging

Package the add-on so the archive has exactly one top-level add-on folder:

```text
Kimodo_Blender_Bridge.zip
└── Kimodo_Blender_Bridge/
    ├── __init__.py
    ├── blender_manifest.toml
    ├── bridge_server.py
    └── ...
```

Do not include `.git`, model weights, venvs, Hugging Face tokens or generated
motions in a release archive.

## License and attribution

The add-on manifest declares GPL-2.0-or-later. Preserve upstream copyright and
attribution when redistributing modified versions.

NVIDIA Kimodo code and model weights are separate works governed by their own
licenses. Users are responsible for accepting the applicable Hugging Face gated
model terms and NVIDIA model license.

## 中文快速配置

已经单独安装 Kimodo 的用户不要点击自动安装：

1. Blender 的 `N` 面板打开 **Kimodo → Connection**。
2. 选择 **External**。
3. `Kimodo Python` 指向现有虚拟环境里的 Python。
4. `Kimodo Root` 填源码仓库根目录。
5. `HF_HOME` 填现有 Hugging Face 缓存。
6. 8GB 显卡选择 **External API**，URL 使用
   `http://127.0.0.1:9550/`，并提前启动 CPU 文本编码服务。
7. 模型填写 `Kimodo-SOMA-RP-v1.1`。
8. 点击 **Validate Environment**，通过后点击 **Start Kimodo**。
9. 在 Quick Generate 或 Motion Segments 中输入英文提示词并生成。
10. 在 Retarget 中检查骨骼映射，应用约束并 Bake。

External 模式不会再安装第二份 Kimodo、PyTorch 或模型，也不要求安装
Kimodo Web Demo/Viser。


## Windows Blender + existing WSL2 Kimodo

The External installation mode supports a WSL backend for running Kimodo from
Windows-hosted Blender without installing a second PyTorch/Kimodo environment.

1. In the Connection panel, set **Execution** to **WSL**.
2. Set **WSL Distribution** to the exact name from `wsl -l -q` (for example,
   `Ubuntu-22.04`).
3. Set **Kimodo Python / venv** to the Linux executable path, for example
   `/home/<user>/AI/kimodo/.venv/bin/python`.
4. Leave **Kimodo source root** and **HF_HOME** blank when Kimodo is already
   installed in that venv and uses the default Linux Hugging Face cache.
5. Select a model that is actually cached in that WSL distribution. The
   Environment Check reports the selected model/cache status.
6. If no text-encoder HTTP service is running, choose **Local** for Text
   Encoder. Choose **External API** only when the configured URL is reachable
   from the Windows Blender process and the WSL Kimodo process.

The add-on translates its own Windows script path and generated output
directories with `wslpath`. Generated BVH/NPZ paths are translated back to
Windows before Blender imports or opens them. The WSL Python, Kimodo source,
and Hugging Face cache remain in Linux; no second model download is intended.

This backend requires WSL2, the named distribution to be installed, and the
Windows `wsl.exe` command to be available. It does not install or modify the
user's WSL environment.
