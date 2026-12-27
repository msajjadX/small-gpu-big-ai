# Instructions for an AI assistant: turn a drawing into a 3D toy

You are helping a person repeat episode 4 of "Small GPU, Big AI" on their own computer: a drawing becomes a clean picture, and the picture
becomes a 3D file, on one 16 GB graphics card. Read this whole file first. Run every command from this folder.

## Goal

1. `python install.py --check` ends with exit code 0.
2. `python toy.py build drawings/robot_toy.png` ends with `Your toy: .../my_toys/robot_trellis.glb`.
3. The same works with the person's own drawing, and they have seen the toy turn.

## Ask the person first

- The download is about 26 GB together (10 GB for 3D, 16 GB for the clean picture) and about 6 GB of Python packages. The disk needs about 40 GB.
- The card is busy for up to 20 minutes for one toy (Tesla T4).
- Do not install or change graphics drivers, and do not close their programs, without asking.
- No account and no token is needed. If they have ComfyUI already: this folder uses its own copy and does not touch theirs.

## Check the computer

| Need | How to check |
|---|---|
| Python 3.10 to 3.13 | `python --version` |
| NVIDIA card with 16 GB, about 14 GB of it free | `nvidia-smi` |
| Port 8188 free (a running ComfyUI uses it) | open http://127.0.0.1:8188, it must not answer |

## Commands

    python -m venv .venv                                        then activate it
    pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
    pip install -r requirements.txt
    python install.py                                           ComfyUI and TRELLIS.2 Turbo. --model pixal or both for Pixal3D
    python install.py --check
    python toy.py clean DRAWING "what it is"                    photo of the drawing -> clean picture. --seed N for another try
    python toy.py build PICTURE                                 clean picture -> 3D. --model pixal, --keep-free GB
    python toy.py look FILE.glb                                 makes a web page with the toy next to it and opens it

Test `build` first, with `drawings/robot_toy.png`: it needs no picture model. Then test `clean` with `drawings/dino.jpg` and its words from
`drawings/words.json`. Run the long steps in the background and read the output now and then.

## Look at the clean picture before you build

Compare it with the drawing: same number of legs, eyes and parts, nothing cut off, plain background, turned a little to the side. The 3D
model can only build what it sees there. Fix the words first, then try another seed.

## Expected results (Tesla T4 from 2018, 16 GB)

| | TRELLIS.2 Turbo | Pixal3D |
|---|---|---|
| Robot (with loading the model) | 679 s, 12,685 MiB | 436 s, 12,859 MiB |
| Elephant | 1,093 s, 13,937 MiB | 774 s, 13,377 MiB |
| Castle | 673 s, 12,883 MiB | 619 s, 13,185 MiB |
| Dinosaur | 453 s, 12,077 MiB | 328 s, 12,635 MiB |

File: about 200,000 triangles, a picture of 2048 x 2048 for the colours, 7 to 10 MB.

## If something goes wrong

| What you see | What to do |
|---|---|
| `It stopped at the step UnwrapMesh` | `use_gpu = False`, see README.md. `install.py` does it for cards older than the RTX 30 series |
| `ComfyUI did not start` | read `comfy.log`. Usually a missing package: `pip install -r ComfyUI/requirements.txt` without the lines for torch |
| `ComfyUI stopped, most likely the normal memory ...` | the normal memory (RAM) was full, not the card. Ask the person to close programs. We saw this on a computer with 13 GB |
| `It stopped at the step ...: ... out of memory` | the card is full. `nvidia-smi` shows who uses it. Then `--keep-free 2` |
| `Killed` in `clean` | too little normal memory |
| the page from `look` stays empty | it loads three.js from the internet one time |

## What is in this folder

| File | What it does |
|---|---|
| `install.py` | gets ComfyUI 0.50.0 and the models, checks their fingerprints (sha256) |
| `toy.py` | the three steps: clean, build, look |
| `paint.py` | paints with FLUX.2 klein, first the reader, then the painter, so it fits |
| `workflows/` | our exact settings for ComfyUI (API format) |
| `drawings/` | our ten drawings, their clean pictures (`_toy.png`) and their words |
| `my_toys/`, `ComfyUI/` | made by the programs |
| `toy_notebook.ipynb` | the same thing for Google Colab or Kaggle |
