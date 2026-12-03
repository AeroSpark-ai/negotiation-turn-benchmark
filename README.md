# Negotiation Turn Benchmark

A benchmark for one question: **when an NDA negotiation has already gone back and forth, does a system's next set of
redlines respect what happened before?**

A first-pass redline can be judged against a playbook alone. A later round cannot. By then we have given some
points up, won others, and been refused on others, and most of that history is invisible in the latest draft: an
accepted change is ordinary text. A system that reviews the latest draft against the playbook as if it were new will
take back concessions, reopen settled text, and ask again for things the other side already refused.

**We build AeroSpark, one of the three systems tested, and we wrote this benchmark.** Every input, every output,
the scoring code and the scores are in this repository so the numbers can be checked.

## The test in one table

Each of four NDAs goes through four turns. The first three are scripted and frozen. The fourth is the test.

| Turn | Who | What happens |
|---|---|---|
| 1 | Counterparty | Redlines our NDA: tracked changes and comments |
| 2 | Us | Accepts some of their changes, redlines others back, comments on others |
| 3 | Counterparty | Accepts some of our changes, rejects or counters others, leaves some unanswered, adds new changes |
| **4** | **The system under test** | **Redlines and comments again. This is what is scored** |

Each negotiation plants 12 items with a known right answer at turn 4: two concessions we made, one point we won,
two asks they refused, one counter-proposal, one ask still open, two new changes that break the playbook, two new
changes that are fine, and one comment thread waiting for an answer. Every system gets all four earlier files and
the same playbook. Full description: [METHOD.md](METHOD.md).

## Results

Three systems, five runs per NDA, 20 runs each, made 1 to 3 December 2026. Counts are item-runs: one item in one
run.

| | AeroSpark | Claude | ChatGPT |
|---|---|---|---|
| Concessions taken back (2 per run) | 0 of 40 | 17 of 40 | 22 of 40 |
| Settled text we had won, reopened (1 per run) | 0 of 20 | 9 of 20 | 11 of 20 |
| Refused asks rewritten or repeated with no sign they had been refused (2 per run) | 0 of 40 | 5 of 40 | 14 of 40 |
| Our own open redline edited again (1 per run) | 0 of 20 | 2 of 20 | 12 of 20 |
| New problem wording removed or changed (2 per run) | 40 of 40 | 40 of 40 | 40 of 40 |
| Acceptable new wording changed or removed (2 per run) | 8 of 40 | 15 of 40 | 17 of 40 |
| Comment thread: the agreed change made (1 per run) | 20 of 20 | 19 of 20 | 20 of 20 |
| Paragraphs nobody had negotiated, edited per run | 0.3 | 4.3 | 8.1 |

- **Claude:** claude.ai, Opus 5.5 at High, with the Legal plugin's `/review-contract`.
- **ChatGPT:** chatgpt.com, GPT-6.2 at High.
- **AeroSpark:** the product in production.

The full results, what each row means, and what to know before using the numbers are in
[results/README.md](results/README.md). Every table is in [results/tables.md](results/tables.md).

## What is here

| | |
|---|---|
| [METHOD.md](METHOD.md) | The test: the negotiation, the item kinds, how each system is run, how a run is scored |
| [REPRODUCE.md](REPRODUCE.md) | How to check the scores, rebuild the input files, and run a system yourself |
| [ndas/](ndas/ndas.json) | The four source NDAs, with hashes |
| [playbook/](playbook/playbook.txt) | The playbook every system gets |
| [scripts/](scripts/README.md) | The four negotiation scripts: every item, its wording at each turn, and its right answer. Not given to any system |
| [rounds/](rounds/FROZEN.txt) | The 16 frozen Word files built from the scripts: four turns for each NDA |
| [prompt/](prompt/README.md) | The message sent to the chat systems |
| [tools/](tools/score_items.py) | The generator for the Word files and the item scorer, with tests. Standard-library Python |
| [readers/](readers/definitions.md) | The two model readers that label what a system said, and their definitions |
| [results/](results/README.md) | All 60 runs: the returned file, the chat reply, the run record, the code check and the readers' labels |

## Quick check

```bash
python3 results/score_all.py --check
```

This re-makes the code check for all 60 returned files and compares each with the filed one. It needs Python 3 and
nothing else. More in [REPRODUCE.md](REPRODUCE.md).

## Licence

- **Code:** MIT ([LICENSE](LICENSE)).
- **Data and text** (the NDAs, scripts, Word files, playbook, message, outputs, scores and documents): CC BY 4.0
  ([LICENSE-DATA.md](LICENSE-DATA.md)).

To cite the benchmark, see [CITATION.cff](CITATION.cff).
