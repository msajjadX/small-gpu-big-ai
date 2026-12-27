# Instructions for an AI assistant: build 3D games with a local model

You are helping a person repeat episode 2 of "Small GPU, Big AI" on their own computer. A model on their graphics card writes a
complete 3D browser game from a description. Read this whole file first. Run every command from this folder.

**The local model writes the games, not you.** That is the point of the episode. Help with the setup and with good wishes, and don't
repair or write the game yourself unless the person asks for it.

## Goal

1. `python install.py --check` ends with exit code 0.
2. `python game.py new requests/dragon_1.txt dragon` ends with `Your game: .../my_games/dragon_1.html`.
3. The person can open that file with a double click and play.

## Ask the person first

- The download is about 15 GB, and the disk needs about 20 GB. Tell them and get a yes.
- One round keeps their graphics card busy for 30 to 70 minutes. Tell them before you start one.
- Do not install or change graphics drivers, and do not close their programs, without asking.
- No account and no token is needed.

## Check the computer

| Need | How to check |
|---|---|
| Python 3.10 or newer (nothing else to install, only its own library is used) | `python --version` |
| NVIDIA card with 16 GB, about 14 GB of it free | `nvidia-smi` |

## Commands

    python install.py                                   get the model and the engine (stop and start again as you like)
    python install.py --check                           only look
    python game.py new WORDS NAME                       first round. WORDS is a text file or the text itself
    python game.py better NAME WORDS                    next round, with what should change

Options of `game.py`: `--thinking low|medium|high` (we used high, once medium), `--seed N`, `--layers N` for smaller cards (not tested
by us), `--limit N` for the longest answer in tokens (40000).

Run a round in the background and read its output now and then. It prints a line every 20 seconds. No news for more than 5 minutes
means that something is wrong: look into `model.log`.

## To repeat exactly what we did

For each game (`dragon`, `penguin`, `submarine`):

    python game.py new requests/dragon_1.txt dragon
    python game.py better dragon requests/dragon_2.txt
    python game.py better dragon requests/dragon_3.txt

Our words for round 2 and 3 answer OUR first games. The person's first game will look different, even with the same seed on
another card. So look at their game together and write new wishes. Use our files as an example of good wishes.

Settings (all are the defaults): file UD-Q3_K_XL, context 49152, temperature 1.0, top_p 0.95, top_k 64, seed 7, thinking high. From
round 2 on, the talk has only the first request, the newest game and the new wishes, so it fits into the memory.

## Expected results (Tesla T4 from 2018, 16 GB)

| | we |
|---|---|
| Time for a round | 39 to 71 minutes, of that more than half thinking |
| Speed | 6.8 to 8.5 tokens a second |
| Card memory at the most | 13,753 MiB |
| Size of the answer | 26,000 to 49,000 letters |

## If something goes wrong

| What you see | What to do |
|---|---|
| `Something is missing` | `python install.py` |
| `out of memory` in `model.log` | close other programs that use the card, then `--layers 40`, then less |
| `model.log` speaks of CUDA or a driver | ask the person to update the NVIDIA driver, or `python install.py --engine windows-cuda-12` (or `linux-cuda-12`) |
| `No game this time` | another `--seed`. The unfinished text is in `my_games/NAME/not_finished.txt` |
| The page is empty or freezes | read the error in the browser console, and give it to the model with `game.py better` |

## What is in this folder

| File | What it does |
|---|---|
| `install.py` | downloads the model and the engine, checks their fingerprints (sha256) |
| `game.py` | starts the model, passes the words on, saves the game as one file |
| `requests/` | our exact words, three rounds for each game |
| `games/` | our three finished games |
| `three/` | the 3D library that every game uses |
| `my_games/` | made by `game.py`: the games, and for every round the words, the thoughts and the code |
| `game_notebook.ipynb` | the same thing for Google Colab or Kaggle |
