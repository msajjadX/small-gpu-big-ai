# Zig: a robot helper that works without internet

Episode 5 of **Small GPU, Big AI**. Zig hears you, sees the pictures you show it, thinks, and talks back.
Everything runs on one graphics card with 16 GB. When it is installed, you can pull the internet cable.

You talk to Zig on a page in your browser: hold the green button, ask, and show it a bill, a letter or a menu.

**Three ways to do this**

- **By hand:** follow the four steps below. You copy a few lines, you don't need to write code.
- **With an AI assistant:** download this folder, open it in your AI coding assistant and say:
  *"Read AGENTS.md and set up Zig on this computer."*
- **Only try it, in your browser:** open our notebook
  [in Google Colab](https://colab.research.google.com/github/msajjadX/small-gpu-big-ai/blob/main/05-zig-no-internet/zig_notebook.ipynb) or
  [in Kaggle](https://kaggle.com/kernels/welcome?src=https://github.com/msajjadX/small-gpu-big-ai/blob/main/05-zig-no-internet/zig_notebook.ipynb)
  and run the cells from the top. You need no graphics card. Colab does not give everybody a free one, and there Zig is not offline.

## What you need

| | |
|---|---|
| Graphics card | NVIDIA with 16 GB. With 8 to 12 GB it works too, but much slower (see below) |
| Free space on the disk | about 45 GB, best on an SSD |
| Normal memory | 16 GB |
| Python | 3.10 to 3.13, from [python.org](https://www.python.org/downloads/) |
| A microphone | or you write your questions |

It is free. You need no account.

## Step 1: get this folder

On the main page press the green button **Code**, then **Download ZIP**. Unpack it, and open the folder `05-zig-no-internet`.

## Step 2: install (38 GB, one time)

**Windows:** click into the address line of the folder, write `powershell` and press Enter. Then copy these lines, one by one:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python install.py
```

**Linux:** open a terminal in the folder:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python install.py
```

If the first line fails on Ubuntu, run `sudo apt install python3-venv` and try again.

The download is big. You can stop it and start the last line again, it goes on where it stopped.

## Step 3: wake up Zig

Windows: `.venv\Scripts\python zig.py`
Linux: `.venv/bin/python zig.py`

**Zig is not a morning person.** On our card from 2018 it needed about 8 minutes until the first answer. Then your browser
opens, and from there it is fast. Allow the microphone, hold the green button and talk.

## Step 4: pull the cable

Turn off the Wi-Fi and ask something. To stop Zig, press Ctrl+C in the black window.

## Your card is smaller?

`zig.py` looks how much memory is free and keeps part of the brain in the normal memory of your PC. You can also say it yourself:

| Your card | Start with | A question with a picture took us | Only talking |
|---|---|---|---|
| 16 GB | `zig.py` | 8 seconds in the video, 17 with this folder | 2.4 seconds in the video, 4 with this folder |
| 10 to 12 GB | `zig.py --small 24` | 59 seconds | 12 seconds |
| 8 GB | `zig.py --small 32` | 113 seconds | 25 seconds |

We measured the smaller ones on the same card with less of it in use, not on a real smaller card. The rented computer had a slow
processor, so yours may be faster.

## Make your own robot

Open `words.txt`, change the sentences, and start `zig.py` again. That is all: name, character and rules are in there.
Another voice: `zig.py --speaker am_puck`. The voices are in the [list of Kokoro](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md).

## Repeat our test

`test_zig.py` asks Zig our 16 questions with our recorded voice and our pictures, then plays the locked room from the video,
and shows your numbers next to ours. Stop Zig first, then:

Windows: `.venv\Scripts\python test_zig.py`
Linux: `.venv/bin/python test_zig.py`

Our numbers and every answer of Zig, word for word, are in [results](results/RESULTS.md).

## If it doesn't work

| Problem | Try this |
|---|---|
| "Out of memory" | Close games and other programs, or start with `--small 24` |
| The brain does not start | Update the driver of your NVIDIA card. The reason is in the file `brain.log` |
| No microphone | Open the page as `http://localhost:8123` and allow the microphone in the browser |
| Zig understands wrong words | Speak in English and close to the microphone, or write the question |
| The first answer takes minutes | Normal. Zig reads its word table from the disk. An SSD helps |

**What we tested:** Linux with an NVIDIA Tesla T4 (16 GB). **Not tested yet:** Kaggle, Windows, Mac, AMD and Intel cards. The program is
made for them too. If you try one, tell us how it went.

## The models

| Part | Model | Size | Licence |
|---|---|---|---|
| Brain and eyes | [Qwen4-35B-A3B](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) by Alibaba, made small by ISTA-DASLab | 13.4 GB, eyes 0.9 GB, word table 21.8 GB (stays on the disk) | Apache 2.0 |
| Ears | [TinyASR](https://github.com/dkaraush/tinyasr) by Telegram | 35 MB | GPL 3.0 |
| Voice | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), as a file for [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) | 350 MB | Apache 2.0 |
| Engine | [llama.cpp](https://github.com/ggml-org/llama.cpp), version b13722 | 0.6 to 0.9 GB | MIT |

The models are not in this folder. `install.py` gets them from their own pages. Licences can change, so read them before you use a
model for business.

**Two differences to the video:** there, the voice ran on the graphics card and the ears as a normal program. Here the voice runs
on the processor and the ears as WebAssembly. That is easier to install, and it leaves more room on the card. But it was slower on our
rented computer, which has only two processor cores.

## Please keep in mind

Zig makes mistakes. It read "ten to six" as six minutes past ten. Ask "Are you sure?" when it matters, and in an emergency call for
help and don't ask a robot. The bill, the letter, the menu and the lists in `pictures/` are made up by us.
