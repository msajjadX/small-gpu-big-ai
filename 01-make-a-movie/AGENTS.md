# Instructions for an AI assistant: make a movie with a local model

You are helping a person repeat episode 1 of "Small GPU, Big AI" on their own computer: LTX-2.5 makes video clips with sound on one
16 GB graphics card. Read this whole file first. Run every command from this folder.

## Goal

1. `python install.py --check` ends with exit code 0.
2. `python movie.py clip "..."` ends with `Your clip: .../my_clips/clip_1.mp4`, and the person has seen and heard it.

## Ask the person first

- The download is about 42 GB, plus 16 GB if they also want to paint start pictures. The disk needs 60 GB at first, 30 GB stay.
- One clip keeps the card busy for 5 to 15 minutes on a Tesla T4. The whole film takes more than two hours.
- Do not install or change graphics drivers, and do not close their programs, without asking.
- No account and no token is needed.

## Check the computer

| Need | How to check |
|---|---|
| Python 3.10 or newer | `python --version` |
| NVIDIA card with 16 GB (8 or 12 may work with `--card`) | `nvidia-smi` |
| **Normal memory: 32 GB or more is best** | below 34 GB `movie.py` reads the files from the disk by itself (`--mmap`), which is slower |

## Commands

    python -m venv .venv                                        then activate it
    pip install torch --index-url https://download.pytorch.org/whl/cu128        only needed for start pictures
    pip install -r requirements.txt
    python install.py                                           --model q2 or q8 for the other sizes
    python install.py --check
    python movie.py clip "WORDS"                                --picture FILE, --seed N, --seconds N, --card 12 or 8, --from-disk
    python movie.py picture "WORDS"                             --like FILE keeps the hero of this picture
    python movie.py film                                        our ten clips from shots/shots.json, then my_film.mp4

Run the long steps in the background and read the output now and then. The program's own words are in `movie.log`.

## Good words for a clip

One action, the camera, the sound, in this order, 40 to 70 words. Describe what is there, not what should be missing. `shots/shots.json`
has ten examples. For a film: paint the hero once, then every start picture with `--like` this first picture, and describe the hero
in the same words every time.

## Our settings (all are the defaults)

960 x 544, 24 pictures a second, 121 pictures, 8 steps with the fixed list in `movie.py`, cfg 1.0, euler, seed 7,
`--diffusion-fa --offload-to-cpu`. The reader of the words (Gemma) is squeezed to Q8 by `install.py`.

## Expected results (Tesla T4 from 2018, 16 GB, 50 GB of normal memory)

| | we |
|---|---|
| Clip from words | 330 s, highest use of the card 14,370 MiB |
| Clip from a start picture | 13:21 to 13:38 minutes, up to 14,875 MiB |
| `--card 8` | 383 s, 7,347 MiB |
| `--card 12` | 386 s, 11,451 MiB |

## If something goes wrong

| What you see | What to do |
|---|---|
| `Something is missing` | `python install.py` |
| out of memory in `movie.log` | close programs that use the card, `--card 12`, then `--card 8` |
| the program is `Killed` | too little normal memory: `--from-disk`, `python install.py --model q2`, close programs |
| the ready-made Linux program does not start | `python install.py --engine linux-build` compiles the exact version from the video. It needs `git cmake build-essential nvidia-cuda-toolkit` (ask before you install them) and took more than an hour on two processor cores |

## What is in this folder

| File | What it does |
|---|---|
| `install.py` | gets the program and the models, checks their fingerprints (sha256), squeezes the reader |
| `movie.py` | clip, picture, film |
| `paint.py` | paints with FLUX.2 klein, first the reader, then the painter, so it fits |
| `shots/` | our ten start pictures, their words and seeds |
| `my_clips/`, `models/`, `engine/` | made by the programs |
| `movie_notebook.ipynb` | the same thing for Google Colab or Kaggle |
