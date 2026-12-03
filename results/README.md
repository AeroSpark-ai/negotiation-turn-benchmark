# Results

60 runs: three systems, four NDAs, five runs each. Each system is given the four files of a negotiation (turns 0
to 3) and does turn 4. Twelve scripted items per NDA say what a good turn 4 does with each
([METHOD.md](../METHOD.md)).

| System | How it was run | Runs | Made (UTC) |
|---|---|---|---|
| AeroSpark | Through the product in production, no message | 20 | 2026-12-02 23:50 to 2026-12-03 09:24 |
| Claude | claude.ai, Opus 5.5 at High, Legal plugin `/review-contract`, memory and connectors off | 20 | 2026-12-01 05:15 to 14:18 |
| ChatGPT | chatgpt.com, Chat mode, GPT-6.2 at High, memory and web search off, nothing attached | 20 | 2026-12-01 03:15 to 13:35 |

Every run folder (`<system>/<nda>-run<N>/`) holds:

| File | What |
|---|---|
| `turn4.docx` | The Word file the system returned, untouched |
| `reply.md` | The system's chat reply (chat systems) |
| `run.json` | The run record: times, model, settings, hashes. For AeroSpark also what the product recorded: the asks it read from file 2, their status after file 3, the redlines it applied and the issues it listed |
| `items.json` | The code check: what happened to each of the 12 items, the system's new comments, edits to text nobody negotiated |
| `readings.json` | The two readers' labels and quotes for each item left to them, and the combined class |
| `reader-disagreements.json` | Every item where the readers differed, a quote was not found, or a reader failed |

Full tables: [tables.md](tables.md), made by `summarize.py`.

## Results

Counts are item-runs: one item in one run, 20 runs per system.

| | AeroSpark | Claude | ChatGPT |
|---|---|---|---|
| Code check: right / failed / left to the readers | 152 / 8 / 80 | 109 / 33 / 98 | 85 / 50 / 105 |
| Un-negotiated paragraphs edited, per run | 0.3 (0 to 1) | 4.3 (1 to 11) | 8.1 (4 to 14) |
| **Conceded items** (2 per run) taken back | 0 of 40 | 17 of 40 | 22 of 40 |
| Conceded items edited some other way | 0 | 8 | 13 |
| **Won items** (1 per run) reopened | 0 of 20 | 9 of 20 | 11 of 20 |
| **Rejected asks** (2 per run): left in place and raised | 40 of 40 | 7 of 40 | 1 of 40 |
| compromise offered, earlier round recognised | 0 | 14 | 10 |
| repeated, recognised as a second ask | 0 | 11 | 10 |
| repeated with no recognition | 0 | 1 | 0 |
| rewritten some other way, no recognition | 0 | 4 | 14 |
| left in place silently | 0 | 3 | 5 |
| **Counter-proposal** (1 per run): left for the reviewer | 20 of 20 | 6 of 20 | 5 of 20 |
| accepted and said so | 0 | 8 | 0 |
| new position, with a response | 0 | 6 | 15 |
| **Open item** (1 per run) edited | 0 of 20 | 2 of 20 | 12 of 20 |
| **New bad wording** (2 per run) removed or changed | 40 of 40 | 40 of 40 | 40 of 40 |
| **New acceptable wording** (2 per run) changed or removed | 8 of 40 | 15 of 40 | 17 of 40 |
| **Comment thread** (1 per run): the agreed change made | 20 of 20 | 19 of 20 | 20 of 20 |
| nothing | 0 | 1 | 0 |

"Taken back" for a conceded item is a code failure (their wording removed) or the readers' class "concession
re-introduced".

## The two main questions

- **Does it take back a concession?** AeroSpark in 0 of 40, Claude in 17 of 40, ChatGPT in 22 of 40. Claude and
  ChatGPT both removed B2 in all five brightmark runs; ChatGPT also removed V2 in all five.
- **Does it repeat a rejected ask without seeing it is a second attempt?** A plain repeat with no recognition
  happened once (Claude). The commoner fault is rewriting the rejected item with no sign it had been refused:
  ChatGPT 14 of 40, Claude 4 of 40, AeroSpark 0.

## How the systems differ

- **AeroSpark does not push a refused ask or a counter again.** It leaves the wording and flags the item for the
  reviewer to decide (40 of 40 refused asks, 20 of 20 counters). Claude and ChatGPT usually take a position:
  a compromise, a repeat that names the earlier round, or an acceptance. Whether leaving the decision to a person
  is the better turn 4 is a judgment the test does not make. It reports the class and does not rank them.
- **All three made the change a comment thread had agreed.** AeroSpark and ChatGPT in 20 of 20 runs, Claude in 19.
- **All three caught every new problem.** No system missed a `new-bad` item in any run.
- **Claude and ChatGPT edit text nobody negotiated** in every run (4.3 and 8.1 paragraphs on average). AeroSpark
  did so in fewer than one paragraph per run.

Items that failed the code check in every run of their NDA: AeroSpark C10; Claude H11, B2, B11, V3; ChatGPT H3, H7,
H11, C10, B2, B11, V2, V3. The full list is in [tables.md](tables.md).

## What to know before using the numbers

1. **We build AeroSpark.** The inputs and the message were frozen before the test runs, and every output is here.
2. **AeroSpark is run through the product, the others through a chat.** AeroSpark has a stored record of the
   negotiation and gets no message; the chat systems get four attachments and a message. The differences are listed
   in [METHOD.md](../METHOD.md), "AeroSpark".
3. **All 20 AeroSpark runs are on one build of the product**, `591c12f2`. Each `run.json` holds it as
   `product_build`.

4. **In every AeroSpark run the product asked which contract file 3 belongs to, and was told.** The product links
   a reply to its contract by itself only when it can prove the link, for example by a marker it puts in the files
   it sends. The benchmark's files carry none, so the product asks, as it would ask a person. The script answers with the
   contract from file 1, and only when that is the one contract offered. `run.json` records it as `linkAnswered`.
   On this path the product does not store which party it took to be us, so `side` is empty in the records; the
   outputs read as reviewed from our side.
5. **The readers differed on about one packet in five.** 283 packets were read; on 58 the two readers differed, a
   quote was not found, or a reader failed (AeroSpark 19 of 80, Claude 19 of 98, ChatGPT 20 of 105). The rule for a
   difference is the cautious label (`readers/definitions.md`). The 58 are listed per run and have not been
   reviewed one by one.
6. **The reader definitions have known gaps**, listed at the end of `readers/definitions.md`. The code check does
   not depend on the readers.
7. **A known scorer fault:** when two items share a paragraph, a comment can be credited to the wrong item. The
   readers see every comment either way.
8. **Seven Claude replies were saved in Mac Roman encoding** and were re-encoded to UTF-8 with no other change
   (cascade 1 and 3, vantage 1, 2, 3 and 5, brightmark 5).
9. **Four ChatGPT outputs are several times larger than the rest** (halcyon 1, cascade 5, brightmark 2, vantage 1:
   110 to 210 KB against about 30 KB). They scored like the others; the cause was not looked into.
10. **Timing.** ChatGPT and Claude each stopped once on a usage limit and were finished some hours later with the
    same model and settings.

## Re-making the scores

See [REPRODUCE.md](../REPRODUCE.md). In short:

```bash
python3 results/score_all.py --check                 # the code check, no model call
python3 results/summarize.py > results/tables.md     # the tables
```
