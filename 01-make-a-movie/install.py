"""Step 1: get everything the movie model needs. After this, the internet is not needed any more.

    python install.py              about 42 GB to download, 30 GB stay on the disk. You can stop and start it again
    python install.py --model q2   the smallest file (9.5 GB instead of 14 GB). q8 is the biggest one (22.8 GB)
    python install.py --check      download nothing, only say what is there and what is missing

On Linux you can also build the exact program version from the video yourself: --engine linux-build. That takes long.
Everything lands in this folder: models/ and engine/. To remove it all, delete the folder.
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
ENGINE = HERE / "engine"

# The exact versions from the video. Fixed on purpose: newer files can behave differently.
LTX = "https://huggingface.co/unsloth/LTX-2.5-GGUF/resolve/ac3c540c6025903784336e99b2dc179385c4c3b7/"
VERSION = "43c763e8e1ea88b6fa50a0fa32d420c58ae027ff"
SD = "https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1300-43c763e/"

# name on your disk, address, size in bytes, sha256 (the fingerprint of the file), what it is
MOVIE = {
    "q2": ("ltx-2.5-22b-distilled-UD-Q2_K_XL.gguf", LTX + "distilled/ltx-2.5-22b-distilled-UD-Q2_K_XL.gguf", 9500270976,
           "d6fdc7e117f1a9780bdbe15c898d63c12a7d747847f54b276b69a6be5ce3c57d", "the movie model, small"),
    "q4": ("ltx-2.5-22b-distilled-UD-Q4_K_XL.gguf", LTX + "distilled/ltx-2.5-22b-distilled-UD-Q4_K_XL.gguf", 14000234880,
           "55442750eb0013d94fffaa4dadb577c5f4dc07107ec04389d41444f6e517d980", "the movie model"),
    "q8": ("ltx-2.5-22b-distilled-Q8_0.gguf", LTX + "distilled/ltx-2.5-22b-distilled-Q8_0.gguf", 22779666816,
           "110f262ab19e1580613fd6d0cc9a58b91ddfd79b5dc603d137f4ba3b62a874ba", "the movie model, big"),
}
HELPERS = [
    ("video-vae.safetensors", LTX + "vae/ltx-2.5-video-vae-conv-bf16.safetensors", 1452269922,
     "685b06ee3d9b2039647698fc4ea33175112462fc374e2777312c907897dfce8d", "makes the pictures"),
    ("audio-vae.safetensors", LTX + "vae/ltx-2.5-audio-vae-bf16.safetensors", 364866540,
     "c52733d37f6a7fb7949c3dc0fb468c6cb2169e4d836983a73babb9f0d54837a5", "makes the sound"),
]
# The part that reads your words comes with 26 GB. We squeeze it to half the size, then the big file is deleted.
READER = ("reader.safetensors", LTX + "text_encoders/gemma4-12b-with-proj-ltx-2.5-bf16.safetensors", 26263858182,
          "ef7243612fdae7a75cb4d5cee9433e81380675fb6c213bd98ae74a9cd16561d1", "reads your words")
READER_SMALL = MODELS / "reader_Q8_0.gguf"

# stable-diffusion.cpp, the free program that runs the model, ready-made
# For Linux with an NVIDIA card the makers only publish a Docker image. We take the one layer with the program out of it, so you
# need no Docker. It is two days newer than the version in the video (75c49f8). The two NVIDIA packages come from PyPI.
LAYER = "https://ghcr.io/v2/leejet/stable-diffusion.cpp/blobs/sha256:"
CUDA_PARTS = ["nvidia-cublas-cu12==12.6.4.1", "nvidia-cuda-runtime-cu12==12.6.77"]
ENGINES = {
    "linux-cuda": [
        ("sd-cli-linux-cuda.tar.gz", 442078026, "0015a264d1a921c42f070074734c7c25e5f5d8ed2ebd78126735e4a33ffacee9")],
    "windows-cuda": [
        ("sd-master-43c763e-bin-win-cuda12-x64.zip", 450326547, "c0449c418a16f41142dd1846a4511e32bb277765861b7ae6c56169893d6f478d"),
        ("cudart-sd-bin-win-cu12-x64.zip", 563452046, "fe20366827d357c00797eebb58244dddab7fd9a348d70090c3871004c320f38d")],
    "windows-vulkan": [
        ("sd-master-43c763e-bin-win-vulkan-x64.zip", 32961382, "cf6b9b5a947d8f718fa1a1473ebadcc82658d300082cb5eceb071ca72f06d3a5")],
    "linux-vulkan": [
        ("sd-master-43c763e-bin-Linux-Ubuntu-24.04-x86_64-vulkan.zip", 48886215,
         "ef01d5a1198d1a4cf838edfb9bf5eadf7d172887b363b750658b407f10f6b5c0")],
    "mac": [
        ("sd-master-43c763e-bin-Darwin-macOS-26.7.3-arm64.zip", 48836939,
         "17b1414e04cbf4de047200d71b1163440ac5cb8cb71a8537896975a23f0c680d")],
}


def choose_engine():
    if platform.system() == "Darwin":
        return "mac"
    nvidia = shutil.which("nvidia-smi")
    if platform.system() == "Windows":
        return "windows-cuda" if nvidia else "windows-vulkan"
    return "linux-cuda" if nvidia else "linux-vulkan"


def fingerprint(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(8 << 20):
            h.update(block)
    return h.hexdigest()


def download(path, url, size, sha, what, headers=None):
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
            request = urllib.request.Request(url, headers={**(headers or {}), **({"Range": f"bytes={have}-"} if have else {})})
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


def program():
    """The path of sd-cli, or None."""
    name = "sd-cli.exe" if platform.system() == "Windows" else "sd-cli"
    return next((f for f in ENGINE.rglob(name) if f.is_file()), None)


def surroundings():
    """The program finds its own library files with this."""
    env = dict(os.environ)
    folders = {str(f.parent) for f in ENGINE.rglob("*") if ".so" in f.name or f.suffix == ".dll"}
    key = "PATH" if platform.system() == "Windows" else "LD_LIBRARY_PATH"
    env[key] = os.pathsep.join([*sorted(folders), env.get(key, "")])
    return env


def ready_made(engine):
    for name, size, sha in ENGINES[engine]:
        url, headers = SD + name, None
        if engine == "linux-cuda":
            with urllib.request.urlopen("https://ghcr.io/token?scope=repository:leejet/stable-diffusion.cpp:pull", timeout=60) as answer:
                headers = {"Authorization": "Bearer " + json.load(answer)["token"]}      # a visitor's pass, no account
            url = LAYER + sha
        download(ENGINE / name, url, size, sha, "program", headers)
        if name.endswith(".zip"):
            with zipfile.ZipFile(ENGINE / name) as z:
                z.extractall(ENGINE)
        else:
            with tarfile.open(ENGINE / name) as t:
                t.extractall(ENGINE, filter="data")
        (ENGINE / name).unlink()
    if engine == "linux-cuda":
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--target", str(ENGINE / "cuda"), *CUDA_PARTS], check=True)
    if program() and platform.system() != "Windows":
        program().chmod(0o755)


def build():
    """Builds the exact version from the video."""
    for tool in ("git", "cmake", "nvcc"):
        if not shutil.which(tool):
            sys.exit(f"{tool} is missing. On Ubuntu:  sudo apt install git cmake build-essential nvidia-cuda-toolkit\n"
                     "Or take the ready-made program:  python install.py --engine linux-cuda")
    print("Building the program. This takes 10 minutes on a fast computer and more than an hour on a small one ...", flush=True)
    code, log = ENGINE / "code", HERE / "build.log"
    card = subprocess.run(["nvidia-smi", "--query-gpu=compute_cap", "--format=csv,noheader"], capture_output=True, text=True).stdout.split()
    steps = [
        ["git", "clone", "-q", "--recursive", "https://github.com/leejet/stable-diffusion.cpp", str(code)],
        ["git", "-C", str(code), "checkout", "-q", VERSION],
        ["git", "-C", str(code), "submodule", "update", "-q", "--init", "--recursive"],
        ["cmake", "-S", str(code), "-B", str(code / "build"), "-DSD_CUDA=ON", "-DCMAKE_BUILD_TYPE=Release",
         f"-DCMAKE_CUDA_ARCHITECTURES={card[0].replace('.', '')}"],
        ["cmake", "--build", str(code / "build"), "-j", str(os.cpu_count() or 2), "--target", "sd-cli"],
    ]
    with open(log, "w") as out:
        for step in steps:
            if subprocess.run(step, stdout=out, stderr=subprocess.STDOUT).returncode:
                sys.exit(f"This step did not work: {' '.join(step)}\nThe reason is in build.log.")


def main():
    p = argparse.ArgumentParser(description="Get everything the movie model needs.")
    p.add_argument("--model", choices=MOVIE, default="q4")
    p.add_argument("--check", action="store_true", help="download nothing, only look")
    p.add_argument("--engine", choices=[*ENGINES, "linux-build"], help="choose the program yourself")
    a = p.parse_args()
    MODELS.mkdir(exist_ok=True)
    engine, files = a.engine or choose_engine(), [MOVIE[a.model], *HELPERS]
    missing = [f for f in files if not (MODELS / f[0]).exists() or (MODELS / f[0]).stat().st_size != f[2]]
    if a.check:
        for f in files:
            print("MISSING" if f in missing else "ok     ", f[0], f"({f[4]}, {f[2] / 1e9:.2f} GB)")
        print("ok     " if READER_SMALL.exists() else "MISSING", READER_SMALL.name, "(reads your words)")
        print("ok     " if program() else "MISSING", "stable-diffusion.cpp, for this computer:", engine)
        sys.exit(1 if missing or not program() or not READER_SMALL.exists() else 0)

    need = sum(f[2] for f in missing) + (0 if READER_SMALL.exists() else READER[2] + 15e9)
    need -= sum(q.stat().st_size for q in [*MODELS.glob("*.part"), MODELS / READER[0]] if q.exists())
    free = shutil.disk_usage(HERE).free
    print(f"Space needed now: {need / 1e9:.0f} GB. Free on this disk: {free / 1e9:.0f} GB.")
    if need > free:
        sys.exit("There is not enough space on this disk. Move this folder to a bigger one.")

    if not program() or a.engine:
        print("The program:", engine)
        shutil.rmtree(ENGINE, ignore_errors=True)
        ENGINE.mkdir()
        if engine == "linux-build":
            build()
        else:
            ready_made(engine)
        if not program():
            sys.exit("The program is not there after installing. Please look into the folder engine/.")
    for name, url, size, sha, what in files:
        download(MODELS / name, url, size, sha, what)
    if not READER_SMALL.exists():
        download(MODELS / READER[0], *READER[1:])
        print("  squeezing the reader from 26 to 15 GB ...", flush=True)
        half = READER_SMALL.with_name("half_done.gguf")
        r = subprocess.run([str(program()), "-M", "convert", "-m", str(MODELS / READER[0]), "--type", "q8_0", "-o", str(half)],
                           env=surroundings(), capture_output=True, text=True)
        if r.returncode or not half.exists():
            sys.exit("Squeezing did not work: " + (r.stdout + r.stderr)[-1500:])
        half.replace(READER_SMALL)
        (MODELS / READER[0]).unlink()
    print('\nEverything is here. Now make a clip with:  python movie.py clip "your words"')


if __name__ == "__main__":
    main()
