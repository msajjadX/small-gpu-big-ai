"""Step 3, if you like: repeat our test and compare your numbers with ours.

    python test_zig.py               our 16 questions and one round of the locked room (10 to 20 minutes)
    python test_zig.py --rounds 5    as in the video: five rounds of the locked room
    python test_zig.py --only bill,letter --rounds 0

Zig hears our recorded voice and sees our pictures. Your numbers go to results/my_results.json.
Answers are a bit different every time and on every computer. That is normal.
"""
import argparse
import json
import re
import socket
import statistics
import time
from pathlib import Path

import zig as program

HERE = Path(__file__).resolve().parent
QUESTIONS = json.loads((HERE / "questions/questions.json").read_text(encoding="utf-8"))
OURS = json.loads((HERE / "results/our_results.json").read_text(encoding="utf-8"))
NUMBERS = "zero one two three four five six seven eight nine".split()


def internet():
    try:
        socket.create_connection(("1.1.1.1", 443), timeout=4).close()
        return True
    except OSError:
        return False


def exchange(zig, q, seed):
    """One question from the recording to the first spoken sentence. All times are measured."""
    sound = (HERE / "questions" / f"{q['name']}.wav").read_bytes()
    picture = (HERE / "pictures" / q["picture"]).read_bytes() if q["picture"] else None
    start = time.time()
    heard = zig.ears.hear(sound)
    ears = time.time() - start
    wait, sentences = None, []
    for sentence, _ in zig.ask(heard, picture, seed):
        wait = wait or time.time() - start
        sentences.append(sentence)
    return {"name": q["name"], "heard": heard, "answer": " ".join(sentences),
            "ears_s": round(ears, 2), "wait_s": round(wait or time.time() - start, 2)}


def is_right(answer, must):
    """A simple check for words that a right answer needs. Read the answers yourself too."""
    low = " " + answer.lower()
    return all(any(word in low for word in group) for group in must)


def code_in(answer):
    words = re.findall(r"[a-z]+|\d", answer.lower())
    digits = "".join(str(NUMBERS.index(w)) if w in NUMBERS else w if w.isdigit() else "" for w in words)
    code = QUESTIONS["room"]["code"]
    return code if code in digits else digits[:4]


def box_in(answer):
    """The box Zig chooses. In the video our first version of this took the first colour in the sentence,
    and that was sometimes a box Zig had just ruled out. So now "the key is in the ... box" counts first."""
    low = re.sub(r"\bif (?:the key|it) (?:were|was|is)[^,.;]*", "", answer.lower())      # "if it were in red" is no choice
    sure = re.findall(r"(?:key|it)(?:'s| is| must be| has to be| should be)(?: hiding)? (?:in|inside) (?:the )?(red|blue|green)", low)
    sure += re.findall(r"(?:open|pick|choose|try|is|say) (?:the )?(red|blue|green)(?: box| one)?\b", low)
    any_ = [c for no, c in re.findall(r"(not (?:in )?(?:the )?|n't (?:in )?(?:the )?)?\b(red|blue|green)\b", low) if not no]
    return (sure + any_ + [None])[0]


def talk(zig, only, seed):
    results, old = [], {}
    for q in QUESTIONS["talk"]:
        if only and q["name"] not in only:
            continue
        zig.forget()
        if q.get("after") in old:
            zig.messages = list(old[q["after"]])
        r = exchange(zig, q, seed)
        old[q["name"]] = list(zig.messages)
        r["right"] = is_right(r["answer"], q["must"])
        results.append(r)
        print(f"{'RIGHT' if r['right'] else 'WRONG'}  {q['name']}  {r['wait_s']} s\n"
              f"    heard: {r['heard']}\n    Zig:   {r['answer']}", flush=True)
    return results


def locked_room(zig, number):
    print(f"\nLocked room, round {number}")
    steps = {s["name"]: s for s in QUESTIONS["room"]["steps"]}
    zig.forget()
    turns, codes = [], []

    def go(name):
        turns.append(exchange(zig, steps[name], number))
        print(f"    {name[2:]}: {turns[-1]['answer']}", flush=True)
        return turns[-1]["answer"]

    for name in ("r_start", "r_note", "r_clock", "r_shelf", "r_fuses", "r_paper"):
        go(name)
    codes.append(code_in(go("r_code")))
    while codes[-1] != QUESTIONS["room"]["code"] and len(codes) < 3:
        codes.append(code_in(go("r_wrong")))
    box, out = None, False
    if codes[-1] == QUESTIONS["room"]["code"]:
        first = box_in(go("r_boxes"))
        box = box_in(go("r_sure")) or first
        out = box == QUESTIONS["room"]["key"]
        go("r_out" if out else "r_lost")
    print("   ", "OUT!" if out else "Still locked in.", "Codes:", codes, "Box:", box, flush=True)
    return {"round": number, "out": out, "codes_tried": codes, "box_opened": box, "turns": turns}


def middle(numbers):
    return f"{statistics.median(numbers):.1f} s" if numbers else "-"


def main():
    p = argparse.ArgumentParser(description="Repeat our test.")
    p.add_argument("--small", type=int, help="layers of the brain in normal memory: 0, 24, 32 or 40")
    p.add_argument("--no-thinking", action="store_true")
    p.add_argument("--rounds", type=int, default=1, help="rounds of the locked room")
    p.add_argument("--only", default="", help="names of questions, for example bill,letter")
    p.add_argument("--seed", type=int, default=1, help="another number gives other answers")
    a = p.parse_args()
    print("Internet:", "reachable (pull the cable to test like we did)" if internet() else "not found")
    zig = program.Zig(a.small, not a.no_thinking)
    zig.warm_up()
    mine = talk(zig, set(filter(None, a.only.split(","))), a.seed)
    rooms = [locked_room(zig, n + 1) for n in range(a.rounds)]
    (HERE / "results/my_results.json").write_text(
        json.dumps({"questions": mine, "rooms": rooms}, indent=1, ensure_ascii=False), encoding="utf-8")

    names = {r["name"] for r in mine}
    pictures = {q["name"] for q in QUESTIONS["talk"] if q["picture"]}
    ours = [r for r in OURS["questions"] if r["name"] in names and r["try"] == 1
            and r["thinking"] == (not a.no_thinking) and not r["layers_in_normal_memory"]]
    print(f"\n{'':34}{'you':>10}{'we':>10}")
    if mine:
        print(f"{'right answers':34}{sum(r['right'] for r in mine):>7}/{len(mine)}"
              f"{sum(r['right'] for r in ours):>7}/{len(ours)}")
        for label, has in (("wait, only talking (middle)", False), ("wait, with a picture (middle)", True)):
            print(f"{label:34}" + "".join(f"{middle([r['wait_s'] for r in x if (r['name'] in pictures) == has]):>10}"
                                          for x in (mine, ours)))
    if rooms:
        print(f"{'out of the locked room':34}{sum(r['out'] for r in rooms):>7}/{len(rooms)}"
              f"{sum(r['out'] for r in OURS['rooms']):>7}/{len(OURS['rooms'])}")
    print("\nSaved: results/my_results.json")


if __name__ == "__main__":
    main()
