"""Step 2: start Zig.

    python zig.py                    starts everything and opens the page in your browser
    python zig.py --small 24         for a card with about 10 GB (part of the brain stays in normal memory)
    python zig.py --small 32         for a card with about 8 GB
    python zig.py --no-thinking      faster answers, more mistakes (see results/RESULTS.md)

One question goes through four parts, all on this computer:
    your voice -> ears (TinyASR) -> brain and eyes (Qwen4 in llama.cpp) -> voice (Kokoro) -> your speakers
"""
import argparse
import atexit
import base64
import io
import json
import logging
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
import wave
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

logging.getLogger("phonemizer").setLevel(logging.ERROR)      # its warnings about word counts are harmless

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
BRAIN = MODELS / "Qwen4-35B-A3B-GSQ-RCO-IQ2_S-00001-of-00002.gguf"
EYES = MODELS / "mmproj-Qwen4-35B-A3B-BF16.gguf"
WORDS = (HERE / "words.txt").read_text(encoding="utf-8").strip()
BRAIN_PORT = 8090
PAGE_PORT = 8123


# ---------------------------------------------------------------- the ears

class Ears:
    """TinyASR by Telegram. Its ready-made .wasm file runs the same way on Windows, Linux and Mac."""

    def __init__(self):
        import wasmtime
        self.store = wasmtime.Store()
        linker = wasmtime.Linker(self.store.engine)
        clock = wasmtime.FuncType([], [wasmtime.ValType.f64()])
        linker.define(self.store, "env", "now", wasmtime.Func(self.store, clock, time.perf_counter))
        module = wasmtime.Module.from_file(self.store.engine, str(MODELS / "tinyasr.wasm"))
        self.x = linker.instantiate(self.store, module).exports(self.store)
        self.lock = threading.Lock()
        model, m = self.put((MODELS / "en-ru-uk.tzf").read_bytes())
        speech, s = self.put((MODELS / "silero_vad.onnx").read_bytes())
        self.error = self.call("alloc", 512)
        self.models = self.call("load", model, m, speech, s, self.error, 512)
        if not self.models:
            raise RuntimeError("The ears do not start: " + self.text(self.error))
        self.call("dealloc", model, m)
        self.call("dealloc", speech, s)
        self.english, _ = self.put(b"en\0")

    def call(self, name, *values):
        return self.x["tinyasr_" + name](self.store, *values)

    def put(self, data):
        place = self.call("alloc", len(data)) & 0xFFFFFFFF
        self.x["memory"].write(self.store, data, place)
        return place, len(data)

    def text(self, place):
        place &= 0xFFFFFFFF
        memory, out = self.x["memory"], b""
        while b"\0" not in out:
            end = min(place + len(out) + 4096, memory.data_len(self.store))
            out += bytes(memory.read(self.store, place + len(out), end))
        return out.split(b"\0")[0].decode("utf-8", "replace")

    def hear(self, wav):
        """WAV bytes in, text out."""
        with wave.open(io.BytesIO(wav)) as w:
            rate, channels = w.getframerate(), w.getnchannels()
            if w.getsampwidth() != 2:
                raise ValueError("The recording must be a 16 bit WAV file.")
            sound = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype("f4") / 32768
        sound = sound.reshape(-1, channels).mean(axis=1)
        sound = np.concatenate([sound, np.zeros(rate // 2, "f4")])      # half a second of silence at the end
        sound = to_16000(sound, rate)
        with self.lock:
            place, size = self.put(sound.astype("<f4").tobytes())
            job = self.call("file_new", self.models, self.english, 0, self.error, 512)
            if not job:
                raise RuntimeError("The ears: " + self.text(self.error))
            self.call("file_push", job, place, len(sound))
            self.call("file_finish", job)
            words = []
            while part := self.call("file_next", job):
                words += [w["text"] for w in json.loads(self.text(part))]
            self.call("file_free", job)
            self.call("dealloc", place, size)
        return re.sub(r"\s+([,.?!])", r"\1", " ".join(words)).strip()


def to_16000(sound, rate):
    """The ears want 16,000 numbers per second. High tones are removed first, so nothing folds back."""
    if rate == 16000 or not len(sound):
        return sound
    if rate > 16000:
        n = np.arange(-48, 49)
        cut = 0.92 * 16000 / rate
        filt = cut * np.sinc(cut * n) * np.hanning(len(n) + 2)[1:-1]
        sound = np.convolve(sound, filt / filt.sum(), "same")
    new = np.arange(int(len(sound) * 16000 / rate)) * rate / 16000
    return np.interp(new, np.arange(len(sound)), sound).astype("f4")


# ---------------------------------------------------------------- the voice

class Voice:
    """Kokoro-82M. It runs on the normal processor here, so the whole card is free for the brain."""

    def __init__(self, speaker="af_heart"):
        from kokoro_onnx import Kokoro
        self.kokoro = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
        self.speaker = speaker
        self.lock = threading.Lock()
        self.speak("Hello there.")

    def speak(self, text):
        """Text in, WAV bytes out."""
        with self.lock:
            sound, rate = self.kokoro.create(text, voice=self.speaker, speed=1.0, lang="en-us")
        out = io.BytesIO()
        with wave.open(out, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes((np.clip(sound, -1, 1) * 32000).astype("<i2").tobytes())
        return out.getvalue()


# ---------------------------------------------------------------- the brain and the eyes

def free_card_memory():
    """Free memory of the NVIDIA card in MiB, or None."""
    if not shutil.which("nvidia-smi"):
        return None
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout.split()
    return max(int(n) for n in out) if out and out[0].isdigit() else None


def layers_in_normal_memory(free):
    """How much of the brain has to leave the card. The numbers come from our test (results/RESULTS.md)."""
    for needed, layers in ((14200, 0), (9300, 24), (7400, 32), (5100, 40)):
        if free is None or free >= needed:
            return layers
    sys.exit(f"Only {free} MiB of the card are free, Zig needs about 5,100. Close games and other programs.")


class Brain:
    """Qwen4-35B-A3B in llama.cpp. It runs as its own program, and we talk to it on this computer only."""

    def __init__(self, small=0, thinking=True):
        from install import server
        engine = server()
        if not engine:
            sys.exit("The engine is missing. Please run:  python install.py")
        self.thinking = thinking
        self.url = f"http://127.0.0.1:{BRAIN_PORT}"
        command = [str(engine), "-m", str(BRAIN), "--mmproj", str(EYES), "-ngl", "999", "-c", "16384",
                   "-np", "1", "-fa", "on", "--fit", "off", "--jinja", "--cache-ram", "0",
                   "--host", "127.0.0.1", "--port", str(BRAIN_PORT)]
        if small:
            command += ["--n-cpu-moe", str(small)]
        env = dict(os.environ)
        folders = {str(f.parent) for f in (HERE / "engine").rglob("*") if ".so" in f.name or f.suffix == ".dll"}
        path = "PATH" if platform.system() == "Windows" else "LD_LIBRARY_PATH"
        env[path] = os.pathsep.join([*sorted(folders), env.get(path, "")])
        self.log = HERE / "brain.log"
        self.program = subprocess.Popen(command, stdout=open(self.log, "w"), stderr=subprocess.STDOUT, env=env)
        atexit.register(self.stop)
        start = time.time()
        while True:
            if self.program.poll() is not None:
                print(self.log.read_text(errors="replace")[-1500:])
                sys.exit("The brain did not start. The reason is in the lines above and in brain.log.\n"
                         "If they say 'out of memory', try:  python zig.py --small 24")
            try:
                urllib.request.urlopen(self.url + "/health", timeout=3)
                break
            except OSError:
                time.sleep(2)
            if time.time() - start > 1800:
                sys.exit("The brain needed more than 30 minutes and was stopped. See brain.log.")
        print(f"  the brain is loaded ({time.time() - start:.0f} seconds)", flush=True)

    def stop(self):
        if self.program.poll() is None:
            self.program.terminate()

    def answer(self, messages, seed=None):
        """Yields the answer piece by piece, while the brain is still writing it."""
        body = {"messages": messages, "max_tokens": 3000, "stream": True, "top_k": 20}
        if self.thinking:
            body.update(temperature=1.0, top_p=0.95, chat_template_kwargs={"reasoning_effort": "low"})
        else:
            body.update(temperature=0.7, top_p=0.8, chat_template_kwargs={"enable_thinking": False})
        if seed is not None:
            body["seed"] = seed
        request = urllib.request.Request(self.url + "/v1/chat/completions", json.dumps(body).encode(),
                                         {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=900) as stream:
            for line in stream:
                if line.startswith(b"data: {"):
                    for choice in json.loads(line[6:]).get("choices", []):
                        if piece := choice["delta"].get("content"):
                            yield piece


# ---------------------------------------------------------------- everything together

def first_sentence(text):
    """Where the first finished sentence ends, or None. "No." alone is too short, so it waits for the next one."""
    end = re.compile(r"[.!?]\s").search(text, 12)
    return end.end() if end else None


class Zig:
    def __init__(self, small=None, thinking=True, speaker="af_heart"):
        for part in (BRAIN, EYES, MODELS / "tinyasr.wasm", MODELS / "en-ru-uk.tzf", MODELS / "kokoro-v1.0.onnx"):
            if not part.exists():
                sys.exit(f"{part.name} is missing. Please run:  python install.py")
        print("Waking up Zig:", flush=True)
        if small is None:
            small = layers_in_normal_memory(free_card_memory())
            if small:
                print(f"  this card is smaller, so {small} layers of the brain stay in normal memory (slower)")
        self.ears = Ears()
        print("  the ears are ready", flush=True)
        self.voice = Voice(speaker)
        print("  the voice is ready", flush=True)
        self.brain = Brain(small, thinking)
        self.lock = threading.Lock()
        self.forget()

    def forget(self):
        """Start a new talk."""
        self.messages = [{"role": "system", "content": WORDS}]

    def warm_up(self):
        """The very first answer is slow, because parts of the word table come from the disk. So we ask it now."""
        start = time.time()
        for _ in self.brain.answer([*self.messages, {"role": "user", "content": "Hello!"}], seed=1):
            pass
        print(f"  the first answer is done ({time.time() - start:.0f} seconds)", flush=True)

    def ask(self, question, picture=None, seed=None, speak=True):
        """One question. Yields (sentence, its sound as WAV), sentence by sentence, so you hear the first one early."""
        content = [{"type": "text", "text": question}]
        if picture:
            data = "data:image/jpeg;base64," + base64.b64encode(picture).decode()
            content.insert(0, {"type": "image_url", "image_url": {"url": data}})
        with self.lock:
            if len(self.messages) > 25:                # only so much fits: forget the oldest question and answer
                del self.messages[1:3]
            self.messages.append({"role": "user", "content": content})
            whole = waiting = ""
            try:
                for piece in self.brain.answer(self.messages, seed):
                    whole += piece
                    waiting += piece
                    while end := first_sentence(waiting):
                        sentence, waiting = waiting[:end].strip(), waiting[end:]
                        yield sentence, self.voice.speak(sentence) if speak else None
                if waiting.strip():
                    yield waiting.strip(), self.voice.speak(waiting.strip()) if speak else None
            finally:
                if whole.strip():
                    self.messages.append({"role": "assistant", "content": whole.strip()})
                else:
                    self.messages.pop()


# ---------------------------------------------------------------- the page in your browser

def make_handler(zig):
    class Page(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def log_message(self, *_):
            pass

        def mine(self):
            """Only our own page may talk to Zig, not some other website that is open in your browser."""
            here = {f"127.0.0.1:{PAGE_PORT}", f"localhost:{PAGE_PORT}"}
            origin = self.headers.get("Origin")
            return self.headers.get("Host") in here and (not origin or origin.split("//")[-1] in here)

        def send(self, kind, data, code=200):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/" and self.mine():
                self.send("text/html; charset=utf-8", (HERE / "page.html").read_bytes())
            else:
                self.send("text/plain", b"not here", 404)

        def do_POST(self):
            if not self.mine():
                return self.send("text/plain", b"no", 403)
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
            if self.path == "/forget":
                zig.forget()
                return self.send("application/json", b"{}")
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()

            def tell(**event):
                self.wfile.write(json.dumps(event).encode() + b"\n")
                self.wfile.flush()
            try:
                start = time.time()
                question = body.get("text") or zig.ears.hear(base64.b64decode(body["sound"]))
                tell(heard=question)
                if not question:
                    return
                picture = base64.b64decode(body["picture"]) if body.get("picture") else None
                for number, (sentence, sound) in enumerate(zig.ask(question, picture)):
                    more = {"waited": round(time.time() - start, 1)} if number == 0 else {}
                    tell(sentence=sentence, sound=base64.b64encode(sound).decode(), **more)
            except (BrokenPipeError, ConnectionError):
                pass
            except Exception as problem:
                print("Problem:", repr(problem), flush=True)
                tell(problem=str(problem))
    return Page


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))      # so the brain never stays on the card when we stop
    global PAGE_PORT
    p = argparse.ArgumentParser(description="Start Zig.")
    p.add_argument("--small", type=int, help="layers of the brain in normal memory: 0, 24, 32 or 40")
    p.add_argument("--no-thinking", action="store_true", help="faster, but more mistakes")
    p.add_argument("--speaker", default="af_heart", help="another Kokoro voice, for example am_puck")
    p.add_argument("--port", type=int, default=PAGE_PORT)
    p.add_argument("--no-browser", action="store_true", help="do not open the browser")
    a = p.parse_args()
    PAGE_PORT = a.port
    zig = Zig(a.small, not a.no_thinking, a.speaker)
    zig.warm_up()
    page = ThreadingHTTPServer(("127.0.0.1", PAGE_PORT), make_handler(zig))
    address = f"http://localhost:{PAGE_PORT}"
    print(f"\nZig is awake: {address}\nYou can pull the internet cable now. Stop Zig with Ctrl+C.", flush=True)
    if not a.no_browser:
        webbrowser.open(address)
    try:
        page.serve_forever()
    except KeyboardInterrupt:
        print("Good night, Zig.")


if __name__ == "__main__":
    main()
