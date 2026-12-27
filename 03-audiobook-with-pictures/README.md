# An audiobook you can watch

Episode 3 of **Small GPU, Big AI**. One 16 GB graphics card reads your story with a deep voice, paints a picture for every thought
and writes the music. In the end you have one film. Our story is *Three Slow Knocks*, with 44 oil paintings.

![Six of our paintings](results/our_pictures.jpg)

**Three ways to do this**

- **By hand:** follow the steps below.
- **With an AI assistant:** download this folder, open it in your AI coding assistant and say:
  *"Read AGENTS.md and set this up on my computer."*
- **Only try it, in your browser:** open our notebook
  [in Google Colab](https://colab.research.google.com/github/msajjadX/small-gpu-big-ai/blob/main/03-audiobook-with-pictures/audiobook_notebook.ipynb) or
  [in Kaggle](https://kaggle.com/kernels/welcome?src=https://github.com/msajjadX/small-gpu-big-ai/blob/main/03-audiobook-with-pictures/audiobook_notebook.ipynb).
  Colab does not give everybody a free card.

## What you need

| | |
|---|---|
| Graphics card | NVIDIA with 16 GB. The pictures used 14.1 GB of it |
| Free space on the disk | about 35 GB |
| Python | 3.10 to 3.13, from [python.org](https://www.python.org/downloads/) |

It is free, and you need no account.

## Step 1: get this folder

On the main page press the green button **Code**, then **Download ZIP**. Unpack it, and open the folder `03-audiobook-with-pictures`.

## Step 2: install

Open a terminal in the folder. On Windows: click into the address line of the folder, write `powershell` and press Enter.

```
python -m venv .venv
.venv\Scripts\activate
pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
```

On Linux the first two lines are `python3 -m venv .venv` and `source .venv/bin/activate`.
If Ubuntu says that venv is missing: `sudo apt install python3-venv`.

The models (about 21 GB) come by themselves the first time you use them.

## Step 3: make our book

```
python book.py pictures
python book.py voice
python book.py film
```

You get `three_slow_knocks.mp4`. You can stop at any time, it goes on where it was.

**With music:** install [ACE Music](https://github.com/ACE-Music/ACE-Music-V1-Flash) from its own page, then run `python book.py music`
before the last line. The very first start took 20 minutes for us. You can also use any other music: put it into the folder
`three_slow_knocks` as `music_1.flac` (from the start) and `music_2.flac` (for the end).

## Step 4: look, listen, and make the bad ones again

Look at every picture. Of our 44, we painted 13 again: a naked foot in the snow, a table in the middle of a street.

```
python book.py pictures --only 6,25
python book.py voice --only 5
python book.py film
```

The old one stays in the folder with `_try1` in its name.

## Your own story

Copy `our_book/book.json`, give it a new name, for example `my_book.json`, and change it with any text editor:

- `lines`: what the voice says. One or two short sentences each. `pause` is the silence after it, in seconds.
- `pictures`: `at` are the first words where the picture appears, `show` is what we see. Take a new picture for every new thought.
- `look`: the style. It is added to every picture, so all of them fit together.
- `hero`: describe your main person one time. This picture is painted first. Remove our line `"picture"`, or you get our detective.
- In pictures with your hero write `"hero": true` and start with *the same man as in the reference picture*, then the description again.
- `voice`: `how` describes the voice. Remove our line `"sample"`, then the model invents a new one.

Then add `--book my_book.json` to every command.

**Never copy the voice of a real person who did not agree.**

## What we measured (Tesla T4 from 2018, 16 GB)

| Step | Time | Memory of the card |
|---|---|---|
| 44 pictures | 46 minutes, 63 seconds each | 14.1 GB |
| 14 lines of speech, one try each | 6 minutes | 6.5 GB |
| Music, two pieces | about 15 minutes, plus 20 for the first start | 13.4 GB |

At the speed of our [first episode](../01-make-a-movie), the same story as moving video would take more than seven hours.

## If it doesn't work

| Problem | Try this |
|---|---|
| "Killed", or the computer freezes while loading | Not enough normal memory. We needed about 13 GB. Close other programs |
| "CUDA out of memory" | Close games and other programs that use the card |
| Every picture shows another man | Write `"hero": true` and repeat the whole description, every time |
| Strange letters in a picture | The model likes to write. Say what you see instead of what is written there |
| The voice is suddenly another one | Make this line again: `--only 5` |

**What we tested:** Linux with a Tesla T4. We also ran this folder and its notebook from start to end with the first lines of the story:
68 to 90 seconds for each picture, less than half a minute for each line of speech, 25 minutes for the first piece of music. We made
pictures 1 and 3 again and put them next to the ones in the video: almost the same, only small things differ. **Not tested yet:** Kaggle, Windows, newer cards, 12 GB cards, Mac and AMD.

## The models

| Part | Model | Licence |
|---|---|---|
| Pictures | [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) by Black Forest Labs | Apache 2.0 |
| Voice | [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) by OpenBMB | Apache 2.0 |
| Music | [ACE Music V1 Flash](https://github.com/ACE-Music/ACE-Music-V1-Flash) | its own licence: a business that earns more than 500,000 dollars a year must ask first |

Licences can change, so read them before you use a model for business.

**Different from the video:** there we cut the pictures on the exact moment of each word. Here the program guesses this moment from
the number of letters, so a picture can come a little early or late.
