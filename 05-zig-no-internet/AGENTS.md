# Instructions for an AI assistant: set up and run Zig

You are helping a person repeat episode 5 of "Small GPU, Big AI" on their own computer. Zig is a small robot that hears,
sees, thinks and talks on one graphics card with 16 GB, without internet. All code is in this folder. Read this whole file
first. Run every command from this folder.

## Goal

1. `python install.py --check` ends with exit code 0.
2. `python zig.py` prints `Zig is awake: http://localhost:8123`, and the person can talk to Zig on that page.
3. Optional: `python test_zig.py` prints a table that is close to "Expected results" below.

## Ask the person first

- The download is about 38 GB (39 GB for some engines). Tell them the size and get a yes before you start `install.py`.
- Do not install or change graphics drivers, and do not close their programs, without asking.
- Everything stays in this folder. Do not make an account and do not ask for a token: no file here needs one.

## Check the computer

| Need | How to check | If it is missing |
|---|---|---|
| Python 3.10 to 3.13 | `python --version` | ask the person to install it from python.org |
| About 45 GB free on this disk, best an SSD | `install.py` checks it and stops if it is too little | move this folder to a bigger disk |
| NVIDIA card, 16 GB is best, 8 GB at least | `nvidia-smi` | see "Other computers" |
| About 16 GB of normal memory (we had 13 GB) | system settings | more is needed for `--small` |

## Install

Windows (PowerShell):

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python install.py

Linux and Mac:

    python3 -m venv .venv          (if this fails on Ubuntu: sudo apt install python3-venv, ask the person first)
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python install.py

`install.py` can be stopped and started again, it goes on where it stopped. It chooses the engine by itself and checks the
fingerprint (sha256) of the brain, the word table, the eyes and the engine. Run it in the background: it can take an hour or more.
Do not change the versions in `install.py`. They are the ones from the video.

## Start

    .venv\Scripts\python zig.py          (Windows)
    .venv/bin/python zig.py              (Linux, Mac)

It is ready when it prints `Zig is awake`. On our computer that took about 8 minutes: loading 4:26, the first answer 3:27.
A slow start is normal and not an error. After that you can pull the internet cable.

Options: `--small 24`, `--small 32` or `--small 40` keep part of the brain in normal memory (without the option, `zig.py` looks
at the free card memory and chooses). `--no-thinking` is faster and makes more mistakes. `--speaker am_puck` is another voice.

## Test

    .venv/bin/python test_zig.py                      16 questions and one round of the locked room
    .venv/bin/python test_zig.py --rounds 5           five rounds, as in the video
    .venv/bin/python test_zig.py --only bill,hello --rounds 0      a quick look

Stop `zig.py` before you start the test: both need the whole card and the same port.

## Expected results (Tesla T4 from 2018, 16 GB)

| | we |
|---|---|
| Right answers, 16 questions two times | 30 of 32 |
| Out of the locked room | 4 of 5 rounds |
| Wait, only talking / with a picture (middle values) | 2.4 s / 8.3 s |
| Card memory at the most | 14.5 GB (our voice was on the card too, here it is not) |

The answers are new every time. One or two different answers are no error. Do not change questions, pictures or the word check
to get a better number. If a number is worse, say so and show the answers.

## If something goes wrong

| What you see | What to do |
|---|---|
| `... is missing` | `python install.py`, then `python install.py --check` |
| `out of memory` in `brain.log` | close other programs that use the card (`nvidia-smi` lists them), then `--small 24`, then `--small 32` |
| The brain does not start, `brain.log` speaks of CUDA or a driver | ask the person to update the NVIDIA driver, or try `python install.py --engine windows-cuda-12` (or `linux-cuda-12`) |
| Port 8090 or 8123 is in use | stop the other Zig, or `python zig.py --port 8200` for the page |
| Zig does not hear the microphone | open the page as `http://localhost:8123`, not with another address, and allow the microphone |
| Zig hears wrong words | speak closer to the microphone, in English, or write the question on the page |

## What is in this folder

| File | What it does |
|---|---|
| `install.py` | downloads the models and the engine, with addresses, sizes and fingerprints |
| `zig.py` | ears, brain, eyes and voice, and the small server for the page |
| `page.html` | the page with the microphone and the pictures |
| `words.txt` | the words that make Zig be Zig. Change them to make your own robot |
| `test_zig.py` | our test |
| `questions/`, `pictures/` | our recorded questions and our pictures |
| `results/` | our numbers and every answer word for word |
| `zig_notebook.ipynb` | the same thing for Google Colab or Kaggle, for people without such a card |

How one question runs: WAV from the page -> `Ears.hear` (TinyASR as WebAssembly, on the processor) -> `Zig.ask` sends text and
picture to `llama-server` on port 8090 with `reasoning_effort: low`, temperature 1.0, top_p 0.95, top_k 20 -> every finished
sentence goes to `Voice.speak` (Kokoro) at once -> the page plays it.

Two things that are easy to get wrong if you write your own version:
- The brain has two parts. The second part is the word table (`ngram/...Q8_0.gguf` on the model page), and it must be saved as
  `Qwen4-35B-A3B-GSQ-RCO-IQ2_S-00002-of-00002.gguf` next to the first part. Without it the engine does not start.
- The table stays on the disk and is read when needed. That is why the first answer is slow, and why an SSD helps.

## Other computers

`install.py` can also fetch the engine for AMD and Intel cards (Vulkan) and for a Mac. We have not tested those. Tell the
person so before the big download.
