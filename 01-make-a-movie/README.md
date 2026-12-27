# Make a little movie, with sound

Episode 1 of **Small GPU, Big AI**. The movie model LTX-2.5 is 42 GB big. Our card has 16 GB. It works anyway, and out came
*The Last Bowl*, a small animated film about a robot chef and a wet kitten.

![Six of our start pictures](results/start_pictures.jpg)

**Three ways to do this**

- **By hand:** follow the steps below.
- **With an AI assistant:** download this folder, open it in your AI coding assistant and say:
  *"Read AGENTS.md and set this up on my computer."*
- **Only try it, in your browser:** open our notebook
  [in Google Colab](https://colab.research.google.com/github/msajjadX/small-gpu-big-ai/blob/main/01-make-a-movie/movie_notebook.ipynb) or
  [in Kaggle](https://kaggle.com/kernels/welcome?src=https://github.com/msajjadX/small-gpu-big-ai/blob/main/01-make-a-movie/movie_notebook.ipynb).
  Colab does not give everybody a free card.

## What you need

| | |
|---|---|
| Graphics card | NVIDIA with 16 GB. We also tried limits of 12 and 8 GB, see below |
| **Normal memory** | **32 GB or more is best.** Our test computer had 50 GB. The model waits there until the card needs it |
| Free space on the disk | 60 GB while installing, 30 GB later |
| Python | 3.10 or newer, from [python.org](https://www.python.org/downloads/) |

It is free, and you need no account.

## Step 1: get this folder

On the main page press the green button **Code**, then **Download ZIP**. Unpack it, and open the folder `01-make-a-movie`.

## Step 2: install

Open a terminal in the folder. On Windows: click into the address line of the folder, write `powershell` and press Enter.

```
python -m venv .venv
.venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
python install.py
```

On Linux the first two lines are `python3 -m venv .venv` and `source .venv/bin/activate`.

## Step 3: your first clip

```
python movie.py clip "A small robot waters a tiny flower in a sunny garden. The camera moves in slowly. Sound: birds, dripping water."
```

Five seconds with sound took our card five and a half minutes. Say three things: what happens, how the camera moves, and what we hear.

## Step 4: a film

One clip is not a movie. The trick for more clips with the same hero: **paint a start picture for every clip.**

```
python movie.py picture "A small robot chef behind the counter of a noodle stall, rainy night, glossy 3D animated film."
python movie.py picture "The same small robot chef as in the reference picture sits on a bench." --like my_clips/picture_1.png
python movie.py clip "The robot chef looks up and waves. Sound: soft rain." --picture my_clips/picture_2.png
```

Or make our film again, with our ten start pictures and our words from the folder `shots`:

```
python movie.py film
```

Plan more than two hours for that. You can stop at any time, finished clips are not made again.

## What we measured (Tesla T4 from 2018, 16 GB, 50 GB of normal memory, one try each)

| File | Size | Five seconds of video | Memory of the card |
|---|---|---|---|
| `q2` | 9.5 GB | 6:02 | 14.0 GB |
| `q4`, our choice | 14.0 GB | 5:30 | 14.0 GB |
| `q8` | 22.8 GB | 5:50 | 14.0 GB |
| the full file, nothing squeezed | 42.0 GB | 13:15 | 14.5 GB |

- With a limit for the card: 8 GB took 6:23, 12 GB took 6:26. The limit was inside the program. We had no real smaller card.
- From a start picture it took longer: about 13 and a half minutes for each clip of our film.

We also ran this folder on a small rented computer with only 13 GB of normal memory, with the smallest file (`q2`). It works, but the
files are read from the disk again and again, so our kitten took 10 minutes.

## If it doesn't work

| Problem | Try this |
|---|---|
| "Out of memory" | Close games and other programs, then add `--card 12` or `--card 8` |
| The computer freezes, or the program disappears | Too little normal memory. Add `--from-disk`, and take the small file: `python install.py --model q2` |
| The hero looks different in every clip | Paint start pictures with `--like`, always from the same first picture |
| A painted picture has words or logos in the corner | The model invents them. End your words with *No words or letters anywhere*, or take another `--seed` |
| Things melt or get extra arms | Shorter words, one action for each clip, or another try with `--seed 8` |

**What we tested:** Linux with a Tesla T4. **Not tested yet:** Kaggle, Windows, Mac, AMD and Intel cards.

## The models and programs

| Part | What | Licence |
|---|---|---|
| Movie | [LTX-2.5](https://huggingface.co/Lightricks/LTX-2.5) by Lightricks, [small files by Unsloth](https://huggingface.co/unsloth/LTX-2.5-GGUF) | [its own licence](https://github.com/Lightricks/LTX-2/blob/main/LICENSE-2_x): free, also for business, below 10 million dollars of revenue a year |
| Start pictures | [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) by Black Forest Labs | Apache 2.0 |
| Program | [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp), version 43c763e (on Linux 75c49f8, two days newer) | MIT |

Licences can change, so read them before you use a model for business.
