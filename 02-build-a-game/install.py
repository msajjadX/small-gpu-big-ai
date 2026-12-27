"""Step 1: get everything you need to build games. After this, the internet is not needed any more.

    python install.py            download everything (about 15 GB, you can stop and start it again)
    python install.py --check    download nothing, only say what is there and what is missing
    python install.py --engine windows-cuda-13    choose the engine yourself (see ENGINES below)

Everything lands in this folder: models/ and engine/. To remove it all, delete the folder.
"""
import argparse
import hashlib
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
MUSE = ("https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF/resolve/"
        "3fd47b689ebdc2e160b537717cae869a85e1811a/")
LLAMA = "https://github.com/ggml-org/llama.cpp/releases/download/b13709/"

# name on your disk, address, size in bytes, sha256 (the fingerprint of the file), what it is
FILES = [
    ("Muse-Glimmer-1.5-30B-UD-Q3_K_XL.gguf",
     MUSE + "Muse-Glimmer-1.5-30B-UD-Q3_K_XL.gguf",
     14115152160, "8a52c27e22b8b87391d601a379ba122d27dc7e23b97ac7a477e85ea34cf8e5e0", "the model"),
]

# llama.cpp, the free program that runs the model. One entry per kind of computer.
ENGINES = {
    "windows-cuda-12": [
        ("llama-b13709-bin-win-cuda-12.4-x64.zip", 392403249,
         "7c079de487310882cef1afa1b6f72665cad8834e5472cfd7dd97b0e75af149ba"),
        ("cudart-llama-bin-win-cuda-12.4-x64.zip", 391443627,
         "8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6")],
    "windows-cuda-13": [
        ("llama-b13709-bin-win-cuda-13.5-x64.zip", 229816757,
         "2751fad58559241b43e7919d66be62711d9df49a71f67a3dad2a1125cea7c455"),
        ("cudart-llama-bin-win-cuda-13.5-x64.zip", 426314199,
         "c2bf4cc202bfbaaa7a0b75f5082457c3811326947bb216059b72839d844e9cba")],
    "windows-vulkan": [
        ("llama-b13709-bin-win-vulkan-x64.zip", 31191866,
         "017e29f2820f69d86201befdb816bce8f1f2cc525ec213b51ead2a826cfb1918")],
    "linux-cuda-12": [
        ("llama-b13709-bin-ubuntu-cuda-12.8-x64.tar.gz", 244412431,
         "52ad895e4a770dde913cc85d7891c54cd6e170db180c664683a9bae000bcd854"),
        ("cudart-llama-b13709-bin-ubuntu-cuda-12.8-x64.tar.gz", 594379309,
         "5b89c063a2adca2e7eaaae12f447ee78ac15418e0880f1b20a94cb6fc2aa790a")],
    "linux-cuda-13": [
        ("llama-b13709-bin-ubuntu-cuda-13.5-x64.tar.gz", 227639461,
         "1db09c985ff03c583bab4742f654e0574a0ea213807996069a5a2549832db2b3"),
        ("cudart-llama-b13709-bin-ubuntu-cuda-13.5-x64.tar.gz", 444080183,
         "5a29edea47dc78c90e38914fb8cd6c907dd1404c1225d2f0e906a699fc9bd4c6")],
    "linux-vulkan": [
        ("llama-b13709-bin-ubuntu-vulkan-x64.tar.gz", 29525812,
         "d1a5d5be4bea0f141858469f7d4664911a2d68156176fb5114a5fa3dd8c2fdd3")],
    "mac": [
        ("llama-b13709-bin-macos-arm64.tar.gz", 17924193,
         "3e2bdafa404724c798f578f72f1e11b17d4316207761ef133e0166fddd99c01b")],
}


def nvidia():
    """(driver's CUDA version, the card's generation), or None without an NVIDIA card."""
    if not shutil.which("nvidia-smi"):
        return None
    head = subprocess.run(["nvidia-smi"], capture_output=True, text=True).stdout
    card = subprocess.run(["nvidia-smi", "--query-gpu=compute_cap", "--format=csv,noheader"],
                          capture_output=True, text=True).stdout.split()
    try:
        return float(head.split("CUDA Version:")[1].split()[0]), float(card[0])
    except (IndexError, ValueError):
        return None


def choose_engine():
    if platform.system() == "Darwin":
        return "mac"
    system = "windows" if platform.system() == "Windows" else "linux"
    found = nvidia()
    if not found:
        return f"{system}-vulkan"
    cuda, generation = found
    return f"{system}-cuda-13" if cuda >= 13.5 and generation >= 7.5 else f"{system}-cuda-12"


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


def unpack(archive, folder):
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            z.extractall(folder)
    else:
        with tarfile.open(archive) as t:
            t.extractall(folder, filter="data")


def server():
    """The path of the engine, or None."""
    name = "llama-server.exe" if platform.system() == "Windows" else "llama-server"
    return next(iter(ENGINE.rglob(name)), None)


def main():
    p = argparse.ArgumentParser(description="Get everything you need to build games.")
    p.add_argument("--check", action="store_true", help="download nothing, only look")
    p.add_argument("--engine", choices=ENGINES, help="choose the engine yourself")
    a = p.parse_args()
    MODELS.mkdir(exist_ok=True)
    engine = a.engine or choose_engine()
    missing = [f for f in FILES if not (MODELS / f[0]).exists() or (MODELS / f[0]).stat().st_size != f[2]]
    if a.check:
        for f in FILES:
            print("MISSING" if f in missing else "ok     ", f[0], f"({f[4]}, {f[2] / 1e9:.2f} GB)")
        print("ok     " if server() else "MISSING", "llama.cpp, for this computer:", engine)
        sys.exit(1 if missing or not server() else 0)

    part_done = sum(q.stat().st_size for q in MODELS.glob("*.part"))
    need = sum(f[2] for f in missing) - part_done + (0 if server() else 3e9)
    free = shutil.disk_usage(HERE).free
    print(f"Still to download: {need / 1e9:.1f} GB. Free on this disk: {free / 1e9:.1f} GB.")
    if need > free:
        sys.exit("There is not enough space on this disk. Move this folder to a bigger one.")

    if not server() or a.engine:
        print("The engine:", engine)
        shutil.rmtree(ENGINE, ignore_errors=True)
        ENGINE.mkdir()
        for name, size, sha in ENGINES[engine]:
            download(ENGINE / name, LLAMA + name, size, sha, "engine")
            unpack(ENGINE / name, ENGINE)
            (ENGINE / name).unlink()
        if not server():
            sys.exit("The engine was unpacked, but llama-server is not in it.")
    for name, url, size, sha, what in FILES:
        download(MODELS / name, url, size, sha, what)
    print("\nEverything is here. Now build a game with:  python game.py new requests/dragon_1.txt dragon")


if __name__ == "__main__":
    main()
