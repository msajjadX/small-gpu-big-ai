# Turn a child's drawing into a 3D toy

Episode 4 of **Small GPU, Big AI**. A scribble becomes a 3D file that you can turn around, use in a game or give to a 3D printer.
Microsoft asks for a card with 24 GB for this. We did it with 16.

![Drawing, clean picture, 3D toy](results/three_toys.jpg)

*Left the drawing, in the middle the clean picture, on the right the 3D toy.*

**Three ways to do this**

- **By hand:** follow the steps below.
- **With an AI assistant:** download this folder, open it in your AI coding assistant and say:
  *"Read AGENTS.md and set this up on my computer."*
- **Only try it, in your browser:** open our notebook
  [in Google Colab](https://colab.research.google.com/github/msajjadX/small-gpu-big-ai/blob/main/04-drawing-to-3d-toy/toy_notebook.ipynb) or
  [in Kaggle](https://kaggle.com/kernels/welcome?src=https://github.com/msajjadX/small-gpu-big-ai/blob/main/04-drawing-to-3d-toy/toy_notebook.ipynb).
  Colab does not give everybody a free card.

## What you need

| | |
|---|---|
| Graphics card | NVIDIA with 16 GB. Our ten toys used up to 13.7 GB of it |
| Free space on the disk | about 40 GB |
| Python | 3.10 to 3.13, from [python.org](https://www.python.org/downloads/) |

It is free, and you need no account.

## Step 1: get this folder

On the main page press the green button **Code**, then **Download ZIP**. Unpack it, and open the folder `04-drawing-to-3d-toy`.

## Step 2: install

Open a terminal in the folder. On Windows: click into the address line of the folder, write `powershell` and press Enter.

```
python -m venv .venv
.venv\Scripts\activate
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
python install.py
```

On Linux the first two lines are `python3 -m venv .venv` and `source .venv/bin/activate`.
The last line downloads about 10 GB. The picture model (16 GB) comes by itself at step 3.

## Step 3: from the drawing to a clean picture

Take a photo of the drawing, straight from above and in good light. Say in simple words what it is:

```
python toy.py clean my_drawing.jpg "a green dinosaur with a big smile, orange spikes and a striped party hat"
```

Look at `my_toys/my_drawing_toy.png`. Is every part there? If not, change the words or add `--seed 21`. Please don't skip this step:
in our test the 3D toy made directly from the scribble got two heads and two tails.

No drawing at hand? Our ten are in the folder `drawings`.

## Step 4: from the picture to 3D

```
python toy.py build my_toys/my_drawing_toy.png
python toy.py look my_toys/my_drawing_trellis.glb
```

You get a `.glb` file. It opens in Blender, in most game programs and in 3D Viewer on Windows.

**The second model:** `python install.py --model pixal`, then `python toy.py build PICTURE --model pixal`. Which one is better? It depends
on the toy. TRELLIS.2 Turbo is good at clean shapes, but it loses small dark things like eyes. Pixal3D keeps the face, but sometimes it
leaves a hole. We chose TRELLIS.2 Turbo for five of our ten toys and Pixal3D for five.

## What we measured (Tesla T4 from 2018, 16 GB, one try for every toy)

| Step | Time | Memory of the card |
|---|---|---|
| Drawing to clean picture | 80 to 88 seconds | |
| Clean picture to 3D, TRELLIS.2 Turbo | 7.5 to 18.5 minutes | up to 13.7 GB |
| Clean picture to 3D, Pixal3D | 3 to 17 minutes | up to 13.1 GB |

- That computer had 50 GB of normal memory. We tried this folder and its notebook again on one with only 13 GB, and there Pixal3D
  stopped in the middle. So on a computer with less than 24 GB, `toy.py` now tells ComfyUI to keep less in the normal memory. After
  that, four toys in a row worked: Pixal3D took 6 to 8 minutes and TRELLIS.2 Turbo 11, with at most 9 GB of normal memory in use.
- On a newer card with 24 GB, three toys took 36 to 91 seconds each.
- 17 of 20 shapes were closed, which is what a 3D printer needs. We have not printed one ourselves.
- With `--keep-free 7`, so that only 8 GB were left, the programs still used 8.7 GB (Pixal3D) and 9.5 GB (TRELLIS.2 Turbo).
  We have not tested a real card with 8 or 12 GB.
- The side that the drawing doesn't show is invented. Our castle got a second face on its back.

## If it doesn't work

| Problem | Try this |
|---|---|
| It stops at **UnwrapMesh** | Old cards only. `install.py` repairs this by itself. By hand: in `ComfyUI/comfy_extras/mesh3d/uv_unwrap/parameterize.py` change the line that starts with `use_gpu =` to `use_gpu = False` |
| "ComfyUI stopped, most likely the normal memory of the computer was full" | Close other programs, the browser too. Together with everything else it used 9 GB for us |
| "out of memory" at a step | Something else uses the card. Close games and other AI programs |
| Two heads, or parts are missing | Look at the clean picture. If the mistake is there already, make it again with `--seed 21` |
| "Killed" at step 3 | Not enough normal memory. It worked on a computer with 13 GB. Close other programs |

**Do you like to work in ComfyUI yourself?** Use its own template *Pixal3D & TRELLIS.2: Image to Model*. Our exact settings are in
the folder `workflows`.

**What we tested:** Linux with a Tesla T4. **Not tested yet:** Kaggle, Windows, 12 GB cards, Mac and AMD.

## The models and programs

| Part | What | Licence |
|---|---|---|
| Clean picture | [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) by Black Forest Labs | Apache 2.0 |
| 3D, first model | [TRELLIS.2 Turbo](https://huggingface.co/voyager-so/TRELLIS.2-Turbo) by Voyager, made from [TRELLIS.2](https://huggingface.co/microsoft/TRELLIS.2-4B) by Microsoft | MIT |
| 3D, second model | [Pixal3D](https://huggingface.co/TencentARC/Pixal3D) by Tsinghua University, Victoria University of Wellington and Tencent ARC Lab | MIT |
| Looks at the picture | DINOv3 by Meta | [its own licence](https://ai.meta.com/resources/models-and-libraries/dinov3-license/) |
| Cuts out, guesses the camera | [BiRefNet](https://huggingface.co/Comfy-Org/BiRefNet), [MoGe](https://huggingface.co/Comfy-Org/MoGe) | MIT |
| Program | [ComfyUI](https://github.com/Comfy-Org/ComfyUI) 0.50.0 | GPL 3.0 |
| Our workflows | based on the one [by Voyager](https://github.com/voyager-so/comfyui-voyager-trellis) | MIT |

**Built with DINOv3.** Licences can change, so read them before you use a model for business.
Our ten drawings were made by an AI for the test, no child's drawing is in this folder.
