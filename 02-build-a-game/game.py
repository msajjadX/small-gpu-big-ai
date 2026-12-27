"""Step 2: build a game with words.

    python game.py new requests/dragon_1.txt dragon        your first request  -> my_games/dragon_1.html
    python game.py better dragon requests/dragon_2.txt     what should change  -> my_games/dragon_2.html
    python game.py better dragon "Make the rings bigger."  short wishes can stand here directly

Open the finished file with a double click. One round took our card from 2018 between 39 and 71 minutes.
Everything runs on this computer. The model writes the code, this file only passes your words on and saves the answer.
"""
import argparse
import atexit
import base64
import json
import os
import platform
import re
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = HERE / "models" / "Muse-Glimmer-1.5-30B-UD-Q3_K_XL.gguf"
GAMES = HERE / "my_games"
PORT = 8090
ENDING = "\n\nKeep everything else that works. Reply with the complete HTML file only."


def start_model(layers):
    """Starts llama.cpp with the model and waits until it is ready."""
    from install import server
    engine = server()
    if not engine or not MODEL.exists():
        sys.exit("Something is missing. Please run:  python install.py")
    env = dict(os.environ)
    folders = {str(f.parent) for f in (HERE / "engine").rglob("*") if ".so" in f.name or f.suffix == ".dll"}
    path = "PATH" if platform.system() == "Windows" else "LD_LIBRARY_PATH"
    env[path] = os.pathsep.join([*sorted(folders), env.get(path, "")])
    log = HERE / "model.log"
    program = subprocess.Popen(
        [str(engine), "-m", str(MODEL), "-ngl", str(layers), "-c", "49152", "-np", "1", "-fa", "on", "--fit", "off",
         "--jinja", "--host", "127.0.0.1", "--port", str(PORT)],
        stdout=open(log, "w"), stderr=subprocess.STDOUT, env=env)
    atexit.register(program.terminate)      # the model must not stay on the card when we stop
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    print("Loading the model (14 GB) ...", flush=True)
    start = time.time()
    while True:
        if program.poll() is not None:
            print(log.read_text(errors="replace")[-1500:])
            sys.exit("The model did not start. The reason is above and in model.log. If it says 'out of memory', close games\n"
                     "and other programs, or add  --layers 40  (slower, part of the model stays in normal memory).")
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=3)
            print(f"Ready after {time.time() - start:.0f} seconds.", flush=True)
            return
        except OSError:
            time.sleep(2)


def ask(messages, thinking, seed, limit):
    """Sends the talk to the model and returns its answer. Shows every 20 seconds how far it is."""
    body = {"messages": messages, "max_tokens": limit, "seed": seed, "temperature": 1.0, "top_p": 0.95, "top_k": 64,
            "chat_template_kwargs": {"reasoning_effort": thinking}, "stream": True}
    request = urllib.request.Request(f"http://127.0.0.1:{PORT}/v1/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    thoughts = answer = ""
    end, start, shown = None, time.time(), 0
    with urllib.request.urlopen(request, timeout=3600) as stream:
        for line in stream:
            if not line.startswith(b"data: {"):
                continue
            for choice in json.loads(line[6:]).get("choices", []):
                thoughts += choice["delta"].get("reasoning_content") or ""
                answer += choice["delta"].get("content") or ""
                end = choice.get("finish_reason") or end
            if time.time() - shown > 20:
                shown = time.time()
                doing = f"writing the game, {len(answer):,} letters" if answer else f"thinking, {len(thoughts):,} letters"
                print(f"  {(shown - start) / 60:5.1f} minutes: {doing}", flush=True)
    print(f"Finished after {(time.time() - start) / 60:.1f} minutes.")
    return answer, thoughts, end


def only_the_page(answer):
    """The answer is sometimes wrapped in ``` marks or has a sentence before the page."""
    found = re.search(r"<!doctype html.*?</html>", answer, re.S | re.I) or re.search(r"<html.*?</html>", answer, re.S | re.I)
    return found.group(0) if found else None


def with_three(page):
    """Puts the 3D library three.js inside the page. Then one file is enough, and a double click opens it."""
    def packed(code):
        return "data:text/javascript;base64," + base64.b64encode(code.encode()).decode()
    core = (HERE / "three/three.core.min.js").read_text(encoding="utf-8")
    module = (HERE / "three/three.module.min.js").read_text(encoding="utf-8").replace("./three.core.min.js", "three-core")
    page, found = re.subn(r"""(['"])\./three\.module\.min\.js\1""", '"three-all"', page)
    if not found:
        print("Note: the page does not load three.js the way we asked. Ask for it in the next round if it stays empty.")
        return page
    names = json.dumps({"imports": {"three-core": packed(core), "three-all": packed(module)}})
    place = page.lower().index("<script")
    return page[:place] + f'<script type="importmap">{names}</script>\n' + page[place:]


def words(text):
    file = Path(text)
    try:
        if file.is_file():
            return file.read_text(encoding="utf-8").strip()
    except OSError:
        pass
    return text.strip()


def rounds(name):
    return sorted((GAMES / name).glob("round_*.json"), key=lambda f: int(f.stem.split("_")[1]))


def main():
    p = argparse.ArgumentParser(description="Build a game with words.")
    p.add_argument("what", choices=("new", "better"))
    p.add_argument("first", help="new: your request (text or file).  better: the name of the game")
    p.add_argument("second", help="new: a name for the game.  better: what should change (text or file)")
    p.add_argument("--thinking", choices=("low", "medium", "high"), default="high")
    p.add_argument("--seed", type=int, default=7, help="another number gives another game")
    p.add_argument("--layers", type=int, default=999, help="layers on the card, for smaller cards (not tested by us)")
    p.add_argument("--limit", type=int, default=40000, help="the longest answer, in tokens")
    a = p.parse_args()

    if a.what == "new":
        name, request = a.second, words(a.first)
        if not re.fullmatch(r"[\w-]+", name):
            sys.exit("Please use a simple name for the game: letters, numbers, - and _")
        if rounds(name):
            sys.exit(f"There is already a game called {name}. Take another name, or use:  python game.py better {name} ...")
        messages = [{"role": "user", "content": request}]
        number = 1
    else:
        name, old = a.first, rounds(a.first)
        if not old:
            sys.exit(f"There is no game called {name} yet. Start with:  python game.py new ...")
        # Only the first request, the newest game and the new wishes: so the talk stays short enough for the card.
        first = json.loads(old[0].read_text(encoding="utf-8"))["request"]
        last = json.loads(old[-1].read_text(encoding="utf-8"))["page"]
        request = words(a.second)
        if "complete HTML file" not in request:
            request += ENDING
        messages = [{"role": "user", "content": first}, {"role": "assistant", "content": last},
                    {"role": "user", "content": request}]
        number = len(old) + 1

    start_model(a.layers)
    answer, thoughts, end = ask(messages, a.thinking, a.seed, a.limit)
    folder = GAMES / name
    folder.mkdir(parents=True, exist_ok=True)
    page = only_the_page(answer)
    if not page:
        (folder / "not_finished.txt").write_text(answer or thoughts, encoding="utf-8")
        why = "It became too long." if end == "length" else "There was no complete page in the answer."
        sys.exit(f"No game this time. {why} Try again with another number, for example  --seed 8")
    (folder / f"round_{number}.json").write_text(
        json.dumps({"request": request, "thinking": thoughts, "page": page}, ensure_ascii=False, indent=1), encoding="utf-8")
    game = GAMES / f"{name}_{number}.html"
    game.write_text(with_three(page), encoding="utf-8")
    print(f"\nYour game: {game}\nOpen it with a double click and play. Then say what should be better:\n"
          f"    python game.py better {name} \"...\"")


if __name__ == "__main__":
    main()
