"""Makes an audiobook you can watch, from one file with your story.

    python book.py pictures                  paint all pictures          (our story: 46 minutes on a card from 2018)
    python book.py voice                     speak all lines             (6 minutes)
    python book.py music                     write the music             (20 to 30 minutes, needs ACE Music, see README.md)
    python book.py film                      put everything together     (a few minutes, no card needed)

    python book.py pictures --only 6,25      paint pictures 6 and 25 again, with another try
    python book.py voice --only 5            speak line 5 again, with another try
    python book.py pictures --book my_book.json     your own story. Everything goes into the folder my_book/

What is already there is not made again. So you can stop at any time and go on later.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(file):
    book = json.loads(Path(file).read_text(encoding="utf-8"))
    pictures = []
    for number, line in enumerate(book["lines"], 1):
        for p in line["pictures"]:
            pictures.append(dict(p, line=number))
    return book, pictures


def tries(folder, name):
    """How often this picture or line was made already. Every new try gets another seed."""
    return len(list(folder.glob(f"{name}_try*")))


def keep_old(folder, name, ending):
    now = folder / f"{name}{ending}"
    if now.exists():
        now.rename(folder / f"{name}_try{tries(folder, name) + 1}{ending}")


def pictures(book, shots, folder, only):
    from PIL import Image
    from paint import paint
    folder.mkdir(parents=True, exist_ok=True)
    jobs = []
    hero, own = folder / "hero.jpg", book.get("hero")
    if own and not hero.exists():
        if own.get("picture"):
            shutil.copy(HERE / own["picture"], hero)
        else:
            jobs.append({"file": hero, "words": f"{own['show']} {book['look']}", "seed": own.get("seed", 5)})
    for n, p in enumerate(shots, 1):
        name = f"{n:03d}"
        if n in only:
            keep_old(folder, name, ".jpg")
        if (folder / f"{name}.jpg").exists():
            continue
        jobs.append({"file": folder / f"{name}.jpg", "words": f"{p['show']} {p.get('look', book['look'])}",
                     "seed": p.get("seed", 400 + n) + 1000 * tries(folder, name),
                     "look_at": (lambda: Image.open(hero).convert("RGB").resize((768, 432))) if p.get("hero") else None})
    if not jobs:
        return print("All pictures are there.")
    print(len(jobs), "pictures to paint.")
    for n, picture, seconds in paint(jobs):
        picture.save(jobs[n]["file"], quality=95)
        print(f"  {jobs[n]['file'].name}  {seconds:.0f} s  ({n + 1} of {len(jobs)})", flush=True)


def voice(book, folder, only):
    os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
    import soundfile
    import torch
    folder.mkdir(parents=True, exist_ok=True)
    for n in only:
        keep_old(folder, f"line_{n:02d}", ".wav")
    todo = [n for n in range(1, len(book["lines"]) + 1) if not (folder / f"line_{n:02d}.wav").exists()]
    if not todo:
        return print("All lines are spoken.")
    from huggingface_hub import snapshot_download
    from voxcpm import VoxCPM
    how, sample = book["voice"], folder / "voice.wav"
    model = VoxCPM.from_pretrained(snapshot_download("openbmb/VoxCPM2", revision="7936080b41163874f38610f46f438e2c0757f9fd"), load_denoiser=False)
    rate = model.tts_model.sample_rate

    def speak(text, seed, file, **more):
        start = time.time()
        torch.manual_seed(seed)
        sound = model.generate(text=f"({how['how']}){text}", cfg_value=2.0, inference_timesteps=10, **more)
        soundfile.write(file, sound, rate)
        print(f"  {file.name}: {len(sound) / rate:.1f} s of speech, made in {time.time() - start:.0f} s", flush=True)

    # The model invents a voice from the description. This first recording is then the example for every line,
    # so it is the same person from the first to the last word.
    if not sample.exists():
        if how.get("sample"):
            shutil.copy(HERE / how["sample"], sample)
        else:
            speak(book["lines"][0]["say"], how.get("first_seed", 7), sample)
    for n in todo:
        line = book["lines"][n - 1]
        seed = line.get("seed", 100 + n) + 1000 * tries(folder, f"line_{n:02d}")
        speak(line["say"], seed, folder / f"line_{n:02d}.wav", reference_wav_path=str(sample))


def music(book, folder):
    program = shutil.which("acemusic") or shutil.which("acemusic", path=str(Path.home() / ".local/bin"))
    if not program:
        sys.exit("ACE Music is not installed. You find it here: https://github.com/ACE-Music/ACE-Music-V1-Flash\n"
                 "The film also works without music, or with your own files: " + str(folder / "music_1.flac"))
    folder.mkdir(parents=True, exist_ok=True)
    try:
        for n, piece in enumerate(book.get("music", []), 1):
            file = folder / f"music_{n}.flac"
            if file.exists():
                continue
            start = time.time()
            subprocess.run([program, "run", piece["words"], "-o", str(file)], check=True)
            print(f"  {file.name} made in {(time.time() - start) / 60:.0f} minutes", flush=True)
    finally:      # ACE Music stays on in the background and keeps 13 GB of the card, so we switch it off
        subprocess.run([program, "service", "stop"])


def only_letters(text):
    return re.sub(r"[^\w]", "", text.lower())


def film(book, shots, folder, out):
    import imageio_ffmpeg
    import soundfile
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    def run(*parts):
        r = subprocess.run([ffmpeg, "-y", "-v", "error", *map(str, parts)], capture_output=True, text=True, cwd=folder)
        if r.returncode:
            sys.exit("ffmpeg stopped: " + r.stderr[-1500:])

    # 1. When does each line start?
    clock, starts, lengths = 1.8, [], []
    for n, line in enumerate(book["lines"], 1):
        file = folder / f"line_{n:02d}.wav"
        if not file.exists():
            sys.exit(f"{file.name} is missing. Please run:  python book.py voice")
        starts.append(clock)
        lengths.append(soundfile.info(str(file)).duration)
        clock += lengths[-1] + line.get("pause", 1.0)
    end = clock + 4

    # 2. When does each picture come? At its words. We guess the moment from the number of letters before them.
    times = []
    for n, p in enumerate(shots, 1):
        if not (folder / f"{n:03d}.jpg").exists():
            sys.exit(f"{n:03d}.jpg is missing. Please run:  python book.py pictures")
        say = only_letters(book["lines"][p["line"] - 1]["say"])
        place = say.find(only_letters(p["at"]))
        if place < 0:
            sys.exit(f"Picture {n}: the words \"{p['at']}\" are not in line {p['line']}.")
        times.append(starts[p["line"] - 1] + lengths[p["line"] - 1] * place / len(say) - 0.15)
    times[0] = 0
    if times != sorted(times):
        sys.exit("The pictures are not in the order of the words. Please check the \"at\" words in your book.")

    # 3. Each picture becomes a short clip with a slow zoom, in or out.
    frames = [round(t * 30) for t in times] + [round(end * 30)]
    clips = []
    for n in range(1, len(shots) + 1):
        long = frames[n] - frames[n - 1]
        zoom = f"1+0.07*on/{long}" if n % 2 else f"1.07-0.07*on/{long}"
        run("-i", f"{n:03d}.jpg", "-vf", f"scale=3840:2160:flags=lanczos,zoompan=z='{zoom}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2'"
            f":d={long}:s=1920x1080:fps=30,format=yuv420p", "-frames:v", long, "-c:v", "libx264", "-crf", 18, "-preset", "fast", f"clip_{n:03d}.mp4")
        clips.append(f"file 'clip_{n:03d}.mp4'")
        if n % 10 == 0:
            print(f"  picture {n} of {len(shots)}", flush=True)
    (folder / "clips.txt").write_text("\n".join(clips))

    # 4. Voice and music together. The music is quiet, so that every word stays clear.
    inputs, filters, mix = [], [], []
    for n, t in enumerate(starts):
        inputs += ["-i", f"line_{n + 1:02d}.wav"]
        filters.append(f"[{n}:a]loudnorm=I=-17:TP=-2,aresample=48000,aformat=channel_layouts=stereo,adelay={round(t * 1000)}:all=1[v{n}]")
        mix.append(f"[v{n}]")
    pieces = [(m, folder / f"music_{n}.flac") for n, m in enumerate(book.get("music", []), 1)]
    pieces = [(m, f) for m, f in pieces if f.exists()]
    for k, (m, file) in enumerate(pieces):
        begin = 0 if k == 0 else starts[m["from_line"] - 1] - 1
        stop = starts[pieces[k + 1][0]["from_line"] - 1] + 1 if k + 1 < len(pieces) else end
        inputs += ["-stream_loop", "-1", "-i", file.name]
        filters.append(f"[{len(starts) + k}:a]atrim=0:{stop - begin:.2f},aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-38:TP=-9,"
                       f"aresample=48000,afade=t=in:d=2,afade=t=out:st={stop - begin - 3:.2f}:d=3,adelay={round(begin * 1000)}:all=1[m{k}]")
        mix.append(f"[m{k}]")
    filters.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=longest,apad,atrim=0:{end:.2f},alimiter=limit=0.9:level=0[a]")
    run(*inputs, "-filter_complex", ";".join(filters), "-map", "[a]", "-c:a", "pcm_s16le", "sound.wav")

    run("-f", "concat", "-safe", 0, "-i", "clips.txt", "-i", "sound.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out.resolve())
    for f in folder.glob("clip_*.mp4"):
        f.unlink()
    print(f"\nYour film: {out}  ({end / 60:.1f} minutes{'' if pieces else ', without music'})")


def main():
    p = argparse.ArgumentParser(description="Makes an audiobook you can watch.")
    p.add_argument("what", choices=("pictures", "voice", "music", "film"))
    p.add_argument("--book", default=str(HERE / "our_book" / "book.json"), help="the file with the story")
    p.add_argument("--only", default="", help="numbers to make again, for example 6,25")
    a = p.parse_args()
    book, shots = load(a.book)
    name = "three_slow_knocks" if Path(a.book).resolve().parent.name == "our_book" else Path(a.book).stem
    folder = HERE / name
    only = {int(x) for x in a.only.split(",") if x.strip()}
    if a.what == "pictures":
        pictures(book, shots, folder, only)
    elif a.what == "voice":
        voice(book, folder, only)
    elif a.what == "music":
        music(book, folder)
    else:
        film(book, shots, folder, HERE / f"{name}.mp4")


if __name__ == "__main__":
    main()
