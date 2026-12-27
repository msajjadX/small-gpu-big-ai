"""Turns a drawing into a 3D toy.

    python toy.py clean my_drawing.jpg "a green dinosaur with a big smile and orange spikes"     -> my_toys/my_drawing_toy.png
    python toy.py build my_toys/my_drawing_toy.png                                               -> my_toys/my_drawing_trellis.glb
    python toy.py build my_toys/my_drawing_toy.png --model pixal                                 -> my_toys/my_drawing_pixal.glb
    python toy.py look my_toys/my_drawing_trellis.glb                                            shows it in your browser

Step "clean" turns the drawing into a photo of a real toy. Step "build" turns this photo into a 3D file.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMFY = HERE / "ComfyUI"
TOYS = HERE / "my_toys"
ADDRESS = "http://127.0.0.1:8188/"

TOY = ("Turn this child's drawing into a photo of a real toy made from it: a chunky, smooth, painted vinyl toy with rounded edges. Keep "
       "the same character, the same number of parts, the same colours and the same funny proportions as in the drawing. The whole toy is "
       "visible and stands on its own, turned a third of the way to the side so that its front and its side can both be seen, soft even "
       "studio light, plain light grey background.")


def clean(drawing, words, seed):
    from PIL import Image, ImageOps
    from paint import paint
    TOYS.mkdir(exist_ok=True)
    photo = ImageOps.exif_transpose(Image.open(drawing)).convert("RGB")
    side = max(photo.size)      # a square with a white border, so that nothing of the drawing is cut off
    square = Image.new("RGB", (side, side), "white")
    square.paste(photo, ((side - photo.width) // 2, (side - photo.height) // 2))
    words = words.strip().rstrip(".") + "."
    job = {"words": f"{words[0].upper()}{words[1:]} {TOY}", "seed": seed, "look_at": square.resize((768, 768))}
    out = TOYS / f"{Path(drawing).stem}_toy.png"
    for _, picture, seconds in paint([job], 1024, 1024):
        picture.save(out)
        print(f"\nThe toy picture: {out}  ({seconds:.0f} s)")
    print("Look at it first. Are all the parts there? If not, change the words or add  --seed 21")
    print(f"Then:  python toy.py build {out}")


def ask(path, data=None):
    body = json.dumps(data).encode() if data else None
    request = urllib.request.Request(ADDRESS + path, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return json.load(answer)


def build(picture, model, keep_free):
    if not (COMFY / "main.py").exists():
        sys.exit("ComfyUI is missing. Please run:  python install.py")
    steps = json.loads((HERE / "workflows" / f"{model}.json").read_text(encoding="utf-8"))
    net = steps["5"]["inputs"]["unet_name"]
    if not (COMFY / "models/diffusion_models" / net).exists():
        sys.exit(f"The model is missing. Please run:  python install.py --model {model}")
    TOYS.mkdir(exist_ok=True)
    name = Path(picture).stem.removesuffix("_toy")
    (COMFY / "input").mkdir(exist_ok=True)
    shutil.copy(picture, COMFY / "input" / f"{name}_toy{Path(picture).suffix}")
    steps["1"]["inputs"]["image"] = f"{name}_toy{Path(picture).suffix}"
    steps["47"]["inputs"]["filename_prefix"] = f"toy/{name}_{model}"

    print("Starting ComfyUI ...", flush=True)
    log = open(HERE / "comfy.log", "w", encoding="utf-8")
    more = ["--reserve-vram", str(keep_free)] if keep_free else []
    import psutil      # ComfyUI brings it
    if psutil.virtual_memory().total < 24e9:      # little normal memory: forget every finished step, and lock no memory for the card
        more += ["--cache-none", "--disable-pinned-memory"]
    comfy = subprocess.Popen([sys.executable, "main.py", "--listen", "127.0.0.1", "--port", "8188", "--disable-auto-launch", *more],
                             cwd=COMFY, stdout=log, stderr=subprocess.STDOUT)
    try:
        for _ in range(150):
            if comfy.poll() is not None:
                sys.exit("ComfyUI did not start. The reason is in comfy.log.")
            try:
                ask("system_stats")
                break
            except OSError:
                time.sleep(2)
        start = shown = time.time()
        number = ask("prompt", {"prompt": steps})["prompt_id"]
        print("Building. On a card from 2018 this takes 3 to 18 minutes.", flush=True)
        done = {}
        while number not in done:
            if comfy.poll() is not None:
                sys.exit("ComfyUI stopped, most likely the normal memory of the computer was full (we had 13 GB). Close other programs and "
                         "start again. More is in comfy.log.")
            time.sleep(2)
            try:
                done = ask(f"history/{number}")
            except OSError:      # it is busy or has just stopped: the next round of the loop finds out
                continue
            if time.time() - shown > 60:
                shown = time.time()
                print(f"  {(shown - start) / 60:.0f} minutes", flush=True)
        for kind, message in done[number]["status"].get("messages", []):
            if "error" in kind:
                sys.exit(f"It stopped at the step {message.get('node_type')}: {message.get('exception_message')}")
    finally:
        comfy.terminate()
        comfy.wait()
    made = max((COMFY / "output/toy").glob(f"{name}_{model}*.glb"), key=os.path.getmtime)
    out = TOYS / f"{name}_{model}.glb"
    shutil.copy(made, out)
    print(f"\nYour toy: {out}  ({(time.time() - start) / 60:.1f} minutes)")
    print(f"Turn it around:  python toy.py look {out}\nIt also opens in Blender (File, Import, glTF) and in 3D Viewer on Windows.")


PAGE = """<!doctype html><meta charset="utf-8"><title>%s</title><style>body{margin:0;background:#cfd8e6}canvas{display:block}</style>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.min.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.180.0/examples/jsm/"}}</script>
<script type="module">
import * as THREE from "three"; import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js"; import {OrbitControls} from "three/addons/controls/OrbitControls.js"; import {RoomEnvironment} from "three/addons/environments/RoomEnvironment.js";
const r = new THREE.WebGLRenderer({antialias: true}); r.toneMapping = THREE.NeutralToneMapping; document.body.append(r.domElement); r.setPixelRatio(devicePixelRatio);
const s = new THREE.Scene(), c = new THREE.PerspectiveCamera(35, 1, .01, 100), o = new OrbitControls(c, r.domElement); o.autoRotate = true; o.enableDamping = true;
s.background = new THREE.Color(0xcfd8e6); s.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), .04).texture;
const l = new THREE.DirectionalLight(0xffffff, 1.6); l.position.set(2, 3, 4); s.add(l);
const bytes = Uint8Array.from(atob("%s"), x => x.charCodeAt(0));
new GLTFLoader().parse(bytes.buffer, "", g => { const b = new THREE.Box3().setFromObject(g.scene), m = b.getCenter(new THREE.Vector3()), k = b.getSize(new THREE.Vector3()).length();
  g.scene.position.sub(m); s.add(g.scene); c.position.set(0, k * .35, k * 1.7); });
function size() { r.setSize(innerWidth, innerHeight); c.aspect = innerWidth / innerHeight; c.updateProjectionMatrix(); } addEventListener("resize", size); size();
r.setAnimationLoop(() => { o.update(); r.render(s, c); });
</script>"""


def page(file):
    """One web page with the toy inside. It needs the internet once, for the 3D library three.js."""
    import base64
    file = Path(file)
    out = file.with_suffix(".html")
    out.write_text(PAGE % (file.stem, base64.b64encode(file.read_bytes()).decode()), encoding="utf-8")
    return out


def main():
    p = argparse.ArgumentParser(description="Turns a drawing into a 3D toy.")
    p.add_argument("what", choices=("clean", "build", "look"))
    p.add_argument("file")
    p.add_argument("words", nargs="?", default="", help="clean: what is on the drawing")
    p.add_argument("--model", choices=("trellis", "pixal"), default="trellis")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--keep-free", type=float, default=0, help="GB of the card that ComfyUI should not use")
    a = p.parse_args()
    if not Path(a.file).exists():
        sys.exit(f"{a.file} was not found.")
    if a.what == "clean":
        if not a.words:
            sys.exit('Please say what it is, for example:  python toy.py clean drawing.jpg "a green dinosaur with a big smile"')
        clean(a.file, a.words, a.seed)
    elif a.what == "build":
        build(a.file, a.model, a.keep_free)
    else:
        webbrowser.open(page(a.file).resolve().as_uri())


if __name__ == "__main__":
    main()
