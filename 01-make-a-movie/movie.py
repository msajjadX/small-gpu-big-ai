"""Makes moving pictures with sound.

    python movie.py clip "A tiny robot waters a flower. Sound: birds."             5 seconds from words   -> my_clips/clip_1.mp4
    python movie.py clip "The kitten eats." --picture shots/08.jpg                 5 seconds from a start picture
    python movie.py picture "A tiny robot in a garden, glossy 3D animated film."   paint a start picture  -> my_clips/picture_1.png
    python movie.py picture "The same robot sleeps." --like my_clips/picture_1.png    the same hero in a new scene
    python movie.py film                                                           our film: ten clips, then one film

Card with less memory? Add  --card 12  or  --card 8.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from install import HERE, HELPERS, MODELS, MOVIE, READER_SMALL, program, surroundings

CLIPS = HERE / "my_clips"
STEPS = "1.0,0.99375,0.9875,0.98125,0.975,0.909375,0.725,0.421875,0.0"      # eight steps from noise to picture
CARDS = {16: [], 12: ["--max-vram", "10.5", "--vae-tiling"], 8: ["--max-vram", "6.5", "--vae-tiling"]}


def ffmpeg(*parts):
    import imageio_ffmpeg
    r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", *map(str, parts)], capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg stopped: " + r.stderr[-1500:])


def free_number(name, ending):
    n = 1
    while (CLIPS / f"{name}_{n}{ending}").exists():
        n += 1
    return CLIPS / f"{name}_{n}{ending}"


def normal_memory():
    """GB of normal memory (not the card), or None if we cannot tell."""
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
    except (AttributeError, ValueError, OSError):
        pass
    try:
        import ctypes

        class Memory(ctypes.Structure):
            _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(f"m{i}", ctypes.c_ulonglong) for i in range(7)]
        m = Memory(size=ctypes.sizeof(Memory))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.m0 / 1e9
    except (AttributeError, OSError):
        return None


def clip(words, out, picture=None, seed=7, seconds=5, card=16, model=None, disk=False):
    """One clip. Gives back the seconds it took."""
    CLIPS.mkdir(exist_ok=True)
    net = MODELS / MOVIE[model][0] if model else next((MODELS / MOVIE[k][0] for k in ("q4", "q2", "q8") if (MODELS / MOVIE[k][0]).exists()), None)
    if not program() or not net or not net.exists() or not READER_SMALL.exists():
        sys.exit("Something is missing. Please run:  python install.py")
    memory = normal_memory()
    if memory and memory < 34 and not disk:
        print(f"This computer has {memory:.0f} GB of normal memory. That is little, so the files are read from the disk (slower).")
        disk = True
    raw = out.with_suffix(".webm")
    order = [str(program()), "-M", "vid_gen", "--diffusion-model", str(net), "--llm", str(READER_SMALL),
             "--vae", str(MODELS / HELPERS[0][0]), "--audio-vae", str(MODELS / HELPERS[1][0]), "-p", words,
             "--cfg-scale", "1.0", "--sampling-method", "euler", "--sigmas", STEPS, "-W", "960", "-H", "544", "--fps", "24",
             "--video-frames", str(round(seconds * 3) * 8 + 1), "--seed", str(seed), "--diffusion-fa", "--offload-to-cpu",
             "-v", "-o", str(raw), *CARDS[card], *(["--mmap"] if disk else [])]
    if picture:
        start = CLIPS / "_start.png"
        ffmpeg("-i", picture, "-vf", "scale=960:544:force_original_aspect_ratio=increase:flags=lanczos,crop=960:544", start)
        order += ["-i", str(start)]
    begin = shown = time.time()
    log = HERE / "movie.log"
    with open(log, "w", encoding="utf-8") as f:
        job = subprocess.Popen(order, stdout=f, stderr=subprocess.STDOUT, env=surroundings())
        try:
            while job.poll() is None:
                time.sleep(1)
                if time.time() - shown > 60:
                    shown = time.time()
                    print(f"  {(shown - begin) / 60:.0f} minutes", flush=True)
        finally:
            if job.poll() is None:
                job.terminate()
    if job.returncode or not raw.exists():
        end = log.read_text(encoding="utf-8", errors="replace")[-1200:]
        sys.exit(f"{end}\n\nThe clip was not made. The end of movie.log is above. If the memory was full: close other programs, "
                 "or add  --card 12")
    ffmpeg("-i", raw, "-c:v", "libx264", "-crf", 14, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", out)
    raw.unlink()
    print(f"Your clip: {out}  ({(time.time() - begin) / 60:.1f} minutes)", flush=True)


def film(card, model, disk):
    shots = json.loads((HERE / "shots/shots.json").read_text(encoding="utf-8"))
    files = []
    for n, s in enumerate(shots, 1):
        out = CLIPS / f"film_{n:02d}.mp4"
        files.append(out)
        if out.exists():
            continue
        print(f"Shot {n} of {len(shots)}", flush=True)
        clip(s["words"], out, HERE / s["picture"], s["seed"], 5, card, model, disk)
    names = CLIPS / "film.txt"
    names.write_text("\n".join(f"file '{f.name}'" for f in files))
    ffmpeg("-f", "concat", "-safe", 0, "-i", names, "-c:v", "libx264", "-crf", 16, "-pix_fmt", "yuv420p", "-c:a", "aac", HERE / "my_film.mp4")
    print(f"\nYour film: {HERE / 'my_film.mp4'}")


def picture(words, like, seed):
    from PIL import Image
    from paint import paint
    CLIPS.mkdir(exist_ok=True)
    job = {"words": words, "seed": seed, "look_at": Image.open(like).convert("RGB").resize((1024, 576)) if like else None}
    out = free_number("picture", ".png")
    for _, image, seconds in paint([job], 1344, 768):
        image.save(out)
        print(f"Your picture: {out}  ({seconds:.0f} s)")


def main():
    p = argparse.ArgumentParser(description="Makes moving pictures with sound.")
    p.add_argument("what", choices=("clip", "picture", "film"))
    p.add_argument("words", nargs="?", default="", help="what happens, how the camera moves, what we hear")
    p.add_argument("--picture", help="clip: the first picture")
    p.add_argument("--like", help="picture: another picture with the same hero")
    p.add_argument("--seed", type=int, default=7, help="another number gives another try")
    p.add_argument("--seconds", type=float, default=5)
    p.add_argument("--card", type=int, choices=CARDS, default=16, help="GB of your graphics card")
    p.add_argument("--model", choices=MOVIE, help="q2, q4 or q8, if you have more than one")
    p.add_argument("--from-disk", action="store_true", help="for computers with little normal memory (slower)")
    a = p.parse_args()
    if a.what != "film" and not a.words.strip():
        sys.exit("Please say what we should see, in quotation marks.")
    if a.what == "clip":
        CLIPS.mkdir(exist_ok=True)
        clip(a.words, free_number("clip", ".mp4"), a.picture, a.seed, a.seconds, a.card, a.model, a.from_disk)
    elif a.what == "picture":
        picture(a.words, a.like, a.seed)
    else:
        film(a.card, a.model, a.from_disk)


if __name__ == "__main__":
    main()
