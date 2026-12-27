"""Step 1: get everything Zig needs. After this, the internet is not needed any more.

    python install.py            download everything (about 38 GB, you can stop and start it again)
    python install.py --check    download nothing, only say what is there and what is missing
    python install.py --engine windows-cuda-13    choose the engine yourself (see ENGINES below)

Everything lands in this folder: models/ and engine/. To remove Zig, delete the folder.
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
import gzip
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
ENGINE = HERE / "engine"

# The exact versions from the video. Fixed on purpose: newer files can behave differently.
QWEN = ("https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/resolve/"
        "5b8788d17dd22efd7ba0b78c05ac2d02ce35a121/")
TINYASR = ("https://raw.githubusercontent.com/dkaraush/tinyasr/"
           "39021c5372df3d311c9968583c60331e03ab097b/")
KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
LLAMA = "https://github.com/ggml-org/llama.cpp/releases/download/b13722/"

# name on your disk, address, size in bytes, sha256 (the fingerprint of the file), what it is
FILES = [
    ("Qwen4-35B-A3B-GSQ-RCO-IQ2_S-00001-of-00002.gguf",
     QWEN + "Qwen4-35B-A3B-GSQ-RCO-IQ2_S-00001-of-00002.gguf",
     13386391840, "d7d93422aa6c6dc9b98aec2e641f4d623c01345e51a7252056694c794e09af11", "the brain"),
    # The word table is the second part of the brain. The engine finds it by this name.
    ("Qwen4-35B-A3B-GSQ-RCO-IQ2_S-00002-of-00002.gguf",
     QWEN + "ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf",
     21760487616, "537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e", "the word table"),
    ("mmproj-Qwen4-35B-A3B-BF16.gguf",
     QWEN + "mmproj-Qwen4-35B-A3B-BF16.gguf",
     902822048, "93d26db1c905ea7fe0635cd85ff7622c477b94dc5d6fbe3f9926a14ad123d69a", "the eyes"),
    ("tinyasr.wasm", TINYASR + "web/tinyasr.wasm", 885977, None, "the ears (program)"),
    ("en-ru-uk.tzf.gz", TINYASR + "models/en-ru-uk.tzf.gz", 33400935, None, "the ears (model)"),
    ("silero_vad.onnx.gz", TINYASR + "models/silero_vad.onnx.gz", 1936861, None, "the ears (finds speech)"),
    ("kokoro-v1.0.onnx", KOKORO + "kokoro-v1.0.onnx", 325532387, None, "the voice"),
    ("voices-v1.0.bin", KOKORO + "voices-v1.0.bin", 28214398, None, "the voice (all speakers)"),
]

# llama.cpp, the free program that runs the brain. One entry per kind of computer.
ENGINES = {
    "windows-cuda-12": [
        ("llama-b13722-bin-win-cuda-12.4-x64.zip", 392403320,
         "7be1961076552565d9f67abab327252c0fec4e9a9bb1755afbe0fbe3a29aedf0"),
        ("cudart-llama-bin-win-cuda-12.4-x64.zip", 391443627,
         "8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6")],
    "windows-cuda-13": [
        ("llama-b13722-bin-win-cuda-13.5-x64.zip", 229816828,
         "07bd9885e67c3ec3e754a0f5e81c0fd6bb255b430e721d53dad37cc098479e9c"),
        ("cudart-llama-bin-win-cuda-13.5-x64.zip", 426314199,
         "c2bf4cc202bfbaaa7a0b75f5082457c3811326947bb216059b72839d844e9cba")],
    "windows-vulkan": [
        ("llama-b13722-bin-win-vulkan-x64.zip", 31191856,
         "03eadf1a6bc1f74342bed0d1d02b91332917dd6b9ce863d899d167d8ce8aa264")],
    "linux-cuda-12": [
        ("llama-b13722-bin-ubuntu-cuda-12.8-x64.tar.gz", 244411212,
         "95c2151cf6d22d63252f33b6d85db90b436b6048ac6065e0d840785ade8ca9ce"),
        ("cudart-llama-b13722-bin-ubuntu-cuda-12.8-x64.tar.gz", 594379708,
         "40c1d95ef1e2aa23f5a48b52a347f154344bcb277ec79dc3c7878076b4ca2b25")],
    "linux-cuda-13": [
        ("llama-b13722-bin-ubuntu-cuda-13.5-x64.tar.gz", 227640033,
         "58f20d07e4242eac04412cc54cfa1a7ba621b95420fd59178cfaaf05e6a5e6f3"),
        ("cudart-llama-b13722-bin-ubuntu-cuda-13.5-x64.tar.gz", 444080240,
         "6a526ae7d8528384715b580849265cc037b3d29d15c152ee880cabb59cd0d3d1")],
    "linux-vulkan": [
        ("llama-b13722-bin-ubuntu-vulkan-x64.tar.gz", 29526642,
         "40fa057faaa6157a8515db5b55be4a599ff7b947e8c476ea416565b275cdfe98")],
    "mac": [
        ("llama-b13722-bin-macos-arm64.tar.gz", 17924513,
         "40ba871e5613e1df7121c0504a08c8e582508b2f368bdb7fa99dc828b25f01c7")],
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
    p = argparse.ArgumentParser(description="Get everything Zig needs.")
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
    for packed in MODELS.glob("*.gz"):
        with gzip.open(packed, "rb") as f, open(packed.with_suffix(""), "wb") as g:
            shutil.copyfileobj(f, g)
    print("\nEverything is here. Now start Zig with:  python zig.py")


if __name__ == "__main__":
    main()
