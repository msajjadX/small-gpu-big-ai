# Instructions for an AI assistant: make an audiobook with pictures

You are helping a person repeat episode 3 of "Small GPU, Big AI" on their own computer: a story becomes a film with a voice, painted
pictures and music, all made on one 16 GB graphics card. Read this whole file first. Run every command from this folder.

## Goal

`python book.py film` ends with `Your film: .../three_slow_knocks.mp4`, and the person has looked at the pictures and heard the voice.

## Ask the person first

- The download is about 21 GB for the models and about 5 GB of Python packages. Tell them and get a yes. The disk needs about 35 GB.
- The card is busy for about an hour (Tesla T4). Newer cards should be faster.
- ACE Music is a separate program with its own licence. Let the person decide. The film works without it.
- Do not install or change graphics drivers, and do not close their programs, without asking.
- Never clone the voice of a real person without that person's permission.

## Check the computer

| Need | How to check |
|---|---|
| Python 3.10 to 3.13 | `python --version` |
| NVIDIA card with 16 GB, about 14.5 GB of it free | `nvidia-smi` |
| about 13 GB of normal memory | the computer's settings |

## Commands

    python -m venv .venv                       then activate it
    pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
    pip install -r requirements.txt
    python book.py pictures                    hero first, then all pictures
    python book.py voice
    python book.py music                       only with ACE Music installed (command `acemusic`)
    python book.py film

`--book FILE` uses another story, `--only 6,25` makes these pictures or lines again with another seed. Finished things are never
made twice, so after a stop just run the same command again. Run the long steps in the background and read the output now and then.

First try it small: copy `our_book/book.json`, keep the first two lines, and run all steps with `--book`.

## Expected results (Tesla T4 from 2018, 16 GB)

| | we |
|---|---|
| Reading all words | 85 s |
| One picture, 1280 x 720 | 50 to 77 s |
| Memory of the card, pictures | 14,107 MiB |
| 14 lines (147 s of speech) | 343 s |
| Memory of the card, voice | 6,533 MiB |
| One piece of music | 6 to 10 minutes, the very first one 20 to 26 |

## After the pictures: look at them

Look at every picture yourself if you can, and compare it with its `show` words. Typical mistakes: a second person, wrong hands, letters
in the picture, a foot instead of a shoe print, the hero with a hat. Change the words first (say what is there, not what is missing),
then use `--only`.

## If something goes wrong

| What you see | What to do |
|---|---|
| `Killed` while loading | normal memory is too small. Close programs. Do not load both parts of FLUX at once, `paint.py` avoids that on purpose |
| `CUDA out of memory` | `nvidia-smi` shows who uses the card, ask the person to close it |
| `no kernel image` or very slow pictures on an old card | `help_old_cards()` in `paint.py` must be active, it is chosen by itself |
| voice stops with a torch or torchaudio error | the versions must be torch 2.8.0 and torchaudio 2.8.0 |
| `the words "..." are not in line` | the `at` words must be written exactly as in `say` |

## What is in this folder

| File | What it does |
|---|---|
| `book.py` | the four steps |
| `paint.py` | paints with FLUX.2 klein: first the reader, then the painter, so it fits |
| `our_book/book.json` | our story: every line, every picture, every seed, in the final version |
| `our_book/hero.jpg`, `our_book/voice.wav` | our detective and his invented voice, the examples for all others |
| `audiobook_notebook.ipynb` | the same thing for Google Colab or Kaggle |
