# What we measured

On a rented computer with a Tesla T4 from 2018 (16 GB), 13 GB of normal memory and 2 processor cores, on 27 December 2026.
All connections to the outside were blocked, and the program checked that itself.
Every answer, word for word: [our_results.json](our_results.json).

| | |
|---|---|
| Card memory at the most | 14.5 GB (brain, eyes, voice and work space) |
| Loading the brain | 4 minutes 26 seconds |
| The very first answer | 3 minutes 27 seconds |

## 16 questions

| | Right | Wait, only talking | Wait, with a picture |
|---|---|---|---|
| Thinking first (as in the video) | 30 of 32 (two tries each) | 2.4 s | 8.3 s |
| Without thinking (`--no-thinking`) | 13 of 16 | 1.2 s | 4.8 s |

"Wait" is the time from the end of the question to the first spoken word. The numbers are middle values.
The two wrong answers: the bread in the oven (first try) and the number of toys (first try, 9 instead of 10).

## Less memory on the card (five questions each)

| Layers in normal memory | Card memory | Only talking | With a picture | Right |
|---|---|---|---|---|
| 24 | 9,159 MiB | 11.5 s | 59 s | 5 of 5 |
| 32 | 7,245 MiB | 25 s | 113 s | 4 of 5 |
| 40 | 4,925 MiB | 43 s | 181 s | 4 of 5 |

## The locked room

| Round | Codes tried | Box | Result | Time |
|---|---|---|---|---|
| 1 (in the video) | 3528 | blue | out | 3:47 |
| 2 | 3528 | red | lost | 3:40 |
| 3 | 3528 | blue | out | 3:42 |
| 4 | 3528 | blue | out | 3:10 |
| 5 | 8528, 3528 | blue | out | 4:14 |

In round 2 Zig said blue two times. Our program took the first colour in the sentence, and that was red, a box Zig had just ruled
out. That was our mistake, and `test_zig.py` reads the answer in a better way now.
In round 4 Zig first said blue, and after "Are you sure?" it was not sure any more. We opened the blue box.

## This folder, tried again

After we made this folder we ran all of it once more on such a rented computer:

| | In the video | This folder |
|---|---|---|
| 16 questions right | 30 of 32 (two tries each) | 15 of 16 |
| Wait, only talking | 2.4 s | 8.2 s |
| Wait, with a picture | 8.3 s | 17.9 s |
| Out of the locked room | 4 of 5 | 2 of 4 |
| Card memory | 14.5 GB | 13.1 GB |

It is slower because the voice runs on the processor here, and the rented computer has only two processor cores. All four rounds in the
room found the right code. In two of them Zig chose the green box, which is wrong. The wrong answer was the bread again: Zig heard "10-6"
and not "ten to six".

How the answers are checked: `questions/questions.json` has the words that a right answer needs. That is a simple check, so we read
all answers too.
