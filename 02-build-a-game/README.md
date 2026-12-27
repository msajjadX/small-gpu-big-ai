# Build a 3D game with words

Episode 2 of **Small GPU, Big AI**. You describe a game, and an AI model on your own graphics card writes it: one file that opens
with a double click. You write no code. We built three games this way with a 16 GB card.

**Play ours first:** download [Dragon](games/Dragon_Game.html), [Penguin](games/Penguin_Game.html) or
[Submarine](games/Submarine_Game.html) (press the download button on the page) and open the file with a double click.
You steer with the arrow keys and use the space bar.

**Three ways to do this**

- **By hand:** follow the steps below.
- **With an AI assistant:** download this folder, open it in your AI coding assistant and say:
  *"Read AGENTS.md and set this up on my computer."*
- **Only try it, in your browser:** open our notebook
  [in Google Colab](https://colab.research.google.com/github/msajjadX/small-gpu-big-ai/blob/main/02-build-a-game/game_notebook.ipynb) or
  [in Kaggle](https://kaggle.com/kernels/welcome?src=https://github.com/msajjadX/small-gpu-big-ai/blob/main/02-build-a-game/game_notebook.ipynb).
  Colab does not give everybody a free card.

## What you need

| | |
|---|---|
| Graphics card | NVIDIA with 16 GB. The model used 13.8 GB of it |
| Free space on the disk | about 20 GB |
| Python | 3.10 or newer, from [python.org](https://www.python.org/downloads/) |

It is free. You need no account, and after the download no internet.

## Step 1: get this folder

On the main page press the green button **Code**, then **Download ZIP**. Unpack it, and open the folder `02-build-a-game`.

## Step 2: install (15 GB, one time)

Open a terminal in the folder. On Windows: click into the address line of the folder, write `powershell` and press Enter.

```
python install.py
```

On Linux write `python3` instead of `python`, here and below. You can stop the download and start it again.

## Step 3: build your game

Take our dragon words, or write your own into a text file:

```
python game.py new requests/dragon_1.txt dragon
```

This takes long: 49 minutes for our dragon in the video, and more than an hour when we tried it again. More than half of it the model only thinks. Then open `my_games/dragon_1.html`.

## Step 4: play it and say what should be better

```
python game.py better dragon "The dragon is too big and hides the rings. Make him half as big. Make the sea real water with waves."
```

You get `dragon_2.html`, and the old one stays. We did this two times for each game. That is where the games became good.

## Three tips from us

1. **Tell a story, not a list of code.** Who am I, what do I see, what do the keys do, how do I win?
2. **Play it, then say what you see.** "The sea looks like a brown floor" helps more than "improve the graphics".
3. **Say what must stay.** Otherwise the model changes things you like.

All our words are in the folder `requests`: three rounds for each game. Change the story and keep the last paragraph about three.js.

## What we measured (Tesla T4 from 2018, 16 GB, one try each)

| Game | Round 1 | Round 2 | Round 3 |
|---|---|---|---|
| Dragon | 49 min | 39 min | 43 min |
| Penguin | 55 min | 42 min | 50 min |
| Submarine | 61 min | 71 min | 45 min |

The model wrote 6.8 to 8.5 tokens (pieces of words) a second. A newer card should be faster, we have not measured it.
The bigger 15.7 GB file did not fit whole on the card, and wrote only 4.7 tokens a second.

## If it doesn't work

| Problem | Try this |
|---|---|
| "Out of memory" | Close games and other programs. For a smaller card add `--layers 40`. We have not tested that, and it is slower |
| The game page stays empty | Say it in the next round: `python game.py better dragon "The page stays empty."` In the browser, F12 and *Console* shows a red line, copy it into your words |
| One part is missing or black, for example the sky | The same: F12, *Console*, copy the red line into your words |
| The game freezes | It happened to us with the submarine: one line that never ended. Tell the model |
| "No game this time" | Start again with another number: `--seed 8` |
| It takes too long | `--thinking medium`. Our last submarine round used it. The model then checks its work less |

**Your game will not be the same as ours**, even with the same words. We ran the notebook again with our dragon words and less thinking
(`medium`, then `low`): 22 and 20 minutes, a dragon that flies, steers, breathes fire and collects rings, but the sky stayed black.
The browser showed the reason as a red line. That line is what you give to the model in the next round.

**What we tested:** Linux with a Tesla T4. **Not tested yet:** Kaggle, Windows, Mac, AMD and Intel cards.

## The model and the programs

| Part | What | Licence |
|---|---|---|
| Model | [Muse Glimmer 1.5 30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B) by Meta, [small files by Unsloth](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF), we use UD-Q3_K_XL, 14.1 GB | Apache 2.0 |
| Engine | [llama.cpp](https://github.com/ggml-org/llama.cpp), version b13709 | MIT |
| 3D in the games | [three.js](https://threejs.org), version 180, in the folder `three` and inside every game | MIT |

Licences can change, so read them before you use a model for business.
A game is a small program written by an AI. It runs inside your browser, like any web page.
