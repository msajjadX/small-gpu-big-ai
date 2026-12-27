"""Step 1: get everything the 3D step needs: the free program ComfyUI and the models.

    python install.py                  about 11 GB, you can stop and start it again
    python install.py --model pixal    the other 3D model (about 10 GB), or  --model both
    python install.py --check          download nothing, only say what is there and what is missing

Everything lands in the folder ComfyUI/. To remove it all, delete the folder. (The picture model, 16 GB, comes by itself later.)
"""
import argparse
import hashlib
import importlib.util
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMFY = HERE / "ComfyUI"
MODELS = COMFY / "models"

# The exact versions from the video. Fixed on purpose: newer files can behave differently.
COMFY_VERSION = "908b255d84823bcd8449ce149bdd1ef3706a6490"      # ComfyUI 0.50.0
HF = "https://huggingface.co/"
TRELLIS = HF + "Comfy-Org/TRELLIS.2/resolve/430a9d09b2416687018c8fe8edced2ad4858a439/"
TURBO = HF + "voyager-so/TRELLIS.2-Turbo/resolve/8e7a565b9d7f931e77b329bf21daf916c1763485/"
PIXAL = HF + "Comfy-Org/Pixal3D/resolve/18e1dedea2294d98e81a74897e6e760fb268ac07/"
BIREF = HF + "Comfy-Org/BiRefNet/resolve/884af709e9b795d89dafbf97f29c8d6a2386f5c6/"
MOGE = HF + "Comfy-Org/MoGe/resolve/1484985258ba7ef45c314144fcf0e90924ffbf44/"

# place in ComfyUI/models, address, size in bytes, sha256 (the fingerprint of the file), what it is
BOTH = [
    ("vae/trellis_2_shape_vae_bf16.safetensors", TRELLIS + "vae/trellis_2_shape_vae_bf16.safetensors",
     1095844024, "de0cb4949a76c59ee5c091a995a69bcc8c51d5aeda939f0c641a50d2a72341f4", "builds the shape"),
    ("vae/trellis_2_texture_vae_bf16.safetensors", TRELLIS + "vae/trellis_2_texture_vae_bf16.safetensors",
     948461364, "714e5ebf094a610e12a8e3b5175c18a62f37f6ea4218acb6073644456b73ab0e", "builds the colours"),
    ("background_removal/birefnet.safetensors", BIREF + "background_removal/birefnet.safetensors",
     444473596, "9ab37426bf4de0567af6b5d21b16151357149139362e6e8992021b8ce356a154", "cuts the toy out"),
]
FILES = {
    "trellis": BOTH + [
        ("diffusion_models/trellis_2_turbo_int8_convrot.safetensors", TURBO + "comfyui/trellis_2_turbo_int8_convrot.safetensors",
         5253048176, "aa33744b0cea824bb9d3bf09e54f43fb4106b01d2308eeb9f0b1aa74dbb2526b", "TRELLIS.2 Turbo"),
        ("clip_vision/dino_v3_vit_l.safetensors", TRELLIS + "clip_vision/dino_v3_vit_l.safetensors",
         1212559776, "5cb785e458de7c460579082418af81f5c62380c181599344bdc60898c63468ee", "looks at the picture"),
    ],
    "pixal": BOTH + [
        ("diffusion_models/pixal3d_int8_convrot.safetensors", PIXAL + "diffusion_models/pixal3d_int8_convrot.safetensors",
         5584555824, "4621eac3b715484f79303c7152af641fe0b2b14f4d0e3d394fd6922d00f955ec", "Pixal3D"),
        ("clip_vision/dino_v3_L_naf_fp32.safetensors", PIXAL + "clip_vision/dino_v3_L_naf_fp32.safetensors",
         1215214176, "4ad2ec4e0879a5b5b04cd97325cc37da954a7b6edca5170b86510f17f2b2290f", "looks at the picture"),
        ("geometry_estimation/moge_2_vitl_normal_fp16.safetensors", MOGE + "geometry_estimation/moge_2_vitl_normal_fp16.safetensors",
         661859924, "cb1a692d03235671e959e81360d7b4d9f44aefadb1f852d6ca6aa17799d5e31f", "guesses the camera"),
    ],
}


def fingerprint(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(8 << 20):
            h.update(block)
    return h.hexdigest()


def download(path, url, size, sha, what):
    """Fetches one file. A stopped download goes on where it ended."""
    if path.exists() and path.stat().st_size == size:
        print(f"  already here: {path.name}")
        return
    part = path.with_name(path.name + ".part")
    shown = 0
    for attempt in range(20):
        have = part.stat().st_size if part.exists() else 0
        if have > size:
            part.unlink()
            have = 0
        if have == size:
            break
        try:
            request = urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {})
            with urllib.request.urlopen(request, timeout=60) as answer:
                if have and answer.status != 206:      # the server starts from zero again, so do we
                    have = 0
                with open(part, "ab" if have else "wb") as f:
                    while block := answer.read(4 << 20):
                        f.write(block)
                        have += len(block)
                        if time.time() - shown > 5:
                            shown = time.time()
                            print(f"  {what}: {have / 1e9:.2f} of {size / 1e9:.2f} GB", flush=True)
        except (urllib.error.URLError, OSError) as problem:
            print(f"  the connection broke ({problem}), trying again")
            time.sleep(5)
    if not part.exists() or part.stat().st_size != size:
        sys.exit(f"Could not download {path.name}. Start install.py again, it goes on where it stopped.")
    if sha:
        print(f"  checking {path.name} ...", flush=True)
        if fingerprint(part) != sha:
            part.unlink()
            sys.exit(f"{path.name} arrived damaged and was removed. Please start install.py again.")
    part.replace(path)
    print(f"  done: {path.name}")


def comfy_program():
    if (COMFY / "main.py").exists():
        return
    print("ComfyUI 0.50.0 ...", flush=True)
    packed = HERE / "comfy.zip"
    urllib.request.urlretrieve(f"https://github.com/Comfy-Org/ComfyUI/archive/{COMFY_VERSION}.zip", packed)
    with zipfile.ZipFile(packed) as z:
        z.extractall(HERE)
    packed.unlink()
    for item in (HERE / f"ComfyUI-{COMFY_VERSION}").iterdir():
        target = COMFY / item.name
        if not target.exists():
            COMFY.mkdir(exist_ok=True)
            shutil.move(str(item), str(target))
    shutil.rmtree(HERE / f"ComfyUI-{COMFY_VERSION}")


def comfy_parts():
    """The Python packages of ComfyUI. torch stays as it is: you installed the right one for your card before."""
    import torch
    if importlib.util.find_spec("comfy_kitchen") is None:
        lines = (COMFY / "requirements.txt").read_text().splitlines()
        wanted = [x for x in lines if x.strip() and not re.match(r"(torch|torchvision|torchaudio)\s*($|[<>=~])", x)]
        (HERE / "comfy_parts.txt").write_text("\n".join(wanted))
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(HERE / "comfy_parts.txt")], check=True)
        (HERE / "comfy_parts.txt").unlink()
    # The error from the video: old cards stop at "UnwrapMesh". One line sends this step to the processor instead.
    if torch.cuda.is_available() and torch.cuda.get_device_capability()[0] < 8:
        file = COMFY / "comfy_extras/mesh3d/uv_unwrap/parameterize.py"
        text = file.read_text(encoding="utf-8")
        changed = re.sub(r"^(\s*)use_gpu = .+$", r"\1use_gpu = False", text, flags=re.M)
        if changed != text:
            file.write_text(changed, encoding="utf-8")
            print("An old card: one line in ComfyUI was changed (use_gpu = False).")


def main():
    p = argparse.ArgumentParser(description="Get everything the 3D step needs.")
    p.add_argument("--model", choices=("trellis", "pixal", "both"), default="trellis")
    p.add_argument("--check", action="store_true", help="download nothing, only look")
    a = p.parse_args()
    files = FILES["trellis"] + [f for f in FILES["pixal"] if f not in BOTH] if a.model == "both" else FILES[a.model]
    missing = [f for f in files if not (MODELS / f[0]).exists() or (MODELS / f[0]).stat().st_size != f[2]]
    if a.check:
        print("ok     " if (COMFY / "main.py").exists() else "MISSING", "ComfyUI")
        for f in files:
            print("MISSING" if f in missing else "ok     ", f[0], f"({f[4]}, {f[2] / 1e9:.2f} GB)")
        sys.exit(1 if missing or not (COMFY / "main.py").exists() else 0)
    if importlib.util.find_spec("torch") is None:
        sys.exit("Please install the Python packages first, step 2 in README.md.")
    need, free = sum(f[2] for f in missing) + 1e9, shutil.disk_usage(HERE).free
    print(f"Still to download: {need / 1e9:.1f} GB. Free on this disk: {free / 1e9:.1f} GB.")
    if need > free:
        sys.exit("There is not enough space on this disk. Move this folder to a bigger one.")
    comfy_program()
    comfy_parts()
    for name, url, size, sha, what in files:
        (MODELS / name).parent.mkdir(parents=True, exist_ok=True)
        download(MODELS / name, url, size, sha, what)
    print("\nEverything is here. Now build a toy with:  python toy.py build drawings/robot_toy.png")


if __name__ == "__main__":
    main()
