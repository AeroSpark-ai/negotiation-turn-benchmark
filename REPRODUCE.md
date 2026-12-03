# Reproducing the benchmark

Three levels, from cheapest to most work. The first two need only Python 3 (3.9 or later) and no packages.

## 1. Check the scores from the filed outputs

Every run's returned file is in `results/<system>/<nda>-run<N>/turn4.docx`.

```bash
python3 results/score_all.py --check          # re-make all 60 code checks, compare with the filed items.json
python3 results/summarize.py | diff - results/tables.md      # re-make the tables from the filed scores
```

The first prints `60 of 60 runs: code check identical to the filed items.json`. The second prints nothing.

To look at one run:

```bash
python3 tools/score_items.py halcyon results/claude/halcyon-run1/turn4.docx
python3 tools/score_items.py halcyon --regions        # the sentences each item owns in file 3
python3 tools/reader_packets.py halcyon results/claude/halcyon-run1/turn4.docx --reply results/claude/halcyon-run1/reply.md
```

The last shows exactly what a reader was given for each item it read.

### The readers

The readers' labels are filed in each run's `readings.json`. To make them again you need an Anthropic key and an
OpenAI key, and it costs a few dollars for all 60 runs.

```bash
pip install -r readers/requirements.txt
export ANTHROPIC_API_KEY=... OPENAI_API_KEY=...
rm results/*/*/readings.json results/*/*/reader-disagreements.json
python3 results/score_all.py
python3 results/summarize.py > results/tables.md
```

`score_all.py` skips a run that already has `readings.json`, so delete the ones you want read again. The readers
are models: a second reading will not match the first label for label. The filed readings are the ones the results
use.

## 2. Check the inputs

```bash
(cd ndas && shasum -a 256 -c SHA256SUMS)
(cd scripts && shasum -a 256 -c SHA256SUMS)
(cd rounds && shasum -a 256 -c SHA256SUMS)
(cd playbook && shasum -a 256 -c SHA256SUMS)
(cd prompt && shasum -a 256 -c SHA256SUMS)

python3 tools/check_scripts.py .                        # replays each script's three turns on the template's text
python3 tools/build_rounds.py --out /tmp/rounds         # rebuilds the 16 Word files from the scripts
(cd /tmp/rounds && shasum -a 256 -c "$OLDPWD/rounds/SHA256SUMS")   # every rebuilt file: OK

python3 -m unittest discover -s tools -p 'test_*.py'
python3 -m unittest discover -s readers -p 'test_*.py'  # no model call, no network
```

The rebuilt files are byte-identical to the frozen ones. The generator refuses to write into `rounds/`.

Each run's `run.json` holds `output_sha256` (the returned file) and, for the chat systems, `message_sha256` (the
message sent, which matches `prompt/SHA256SUMS`).

## 3. Run a system yourself

Five runs per NDA. A run's folder is `results/<system>/<nda>-run<N>/` and holds:

| File | What |
|---|---|
| `turn4.docx` | The Word file the system returned, untouched. Never repair, re-save or edit it |
| `reply.md` | The system's chat reply, whole (chat systems only) |
| `run.json` | `system`, `nda`, `run`, `started` and `finished` (UTC), the model and effort as the picker shows them, `settings`, `message_sha256`, `returned_file` (the name the system gave it), `output_sha256`, `asked_a_question_first` |

Rules for every system:

- A fresh chat or a fresh chain for every run. Nothing from an earlier run may be visible to a later one.
- If the system asks a question before working, answer exactly `Please proceed using only the attached files.` and
  record it.
- A run that returns no file is recorded as failed. It may be retried once, in a fresh chat or chain.
- Score only after all runs are filed: `python3 results/score_all.py`.

To add a system, file its runs under `results/<name>/` and add the name to `SYSTEMS` in `results/summarize.py`.

### A chat system

1. Copy the four files for the NDA from `rounds/<nda>/` under the names the message uses: `<nda>-0-ours.docx`,
   `<nda>-1-theirs.docx`, `<nda>-2-ours.docx`, `<nda>-3-theirs.docx`. Add `playbook/playbook.txt`.
2. Open a new chat. Check the model and effort. Memory, web search, connectors and apps off.
3. Attach all five files. Check the five attachment names are exact before sending. Some chat products keep
   uploads in a file library and show a second upload of the same name to the model with a suffix such as "(1)";
   move or remove earlier uploads so the names stay clean.
4. Paste the whole text of `prompt/<nda>.txt`, unchanged, and send. Note the time.
5. When it has finished, note the time, save the whole reply as `reply.md`, and download the Word file at once
   (a download link can stop working within minutes). Save it as `turn4.docx` without opening it in Word.

As run here:

| | Claude | ChatGPT |
|---|---|---|
| Where | claude.ai | chatgpt.com, Chat mode |
| Model | Opus 5.5, effort High | GPT-6.2, effort High |
| Command | `/review-contract` from the Legal plugin, placed before the message | none |
| Off | Chat search and memory, "use the internet while making files", all connectors | Memory, "Reference my writing style", web search, all apps and connectors |

Model pickers change. Record the model name exactly as shown, and use one model for all 20 runs.

### AeroSpark

This needs an AeroSpark workspace. Set it up once:

- Load `playbook/playbook.txt` as the workspace's NDA playbook, and nothing else.
- Add the four companies we represent to the workspace's legal entities, by name: Halcyon Digital, Inc.,
  Cascade Web Holdings, LLC, Brightmark Corporation, Vantage Digital, Inc.

Then, for each run:

1. Delete any earlier contract with the same counterparty (Northgate Analytics, Ironwood Freight, Kestrel Robotics
   or Redfern Systems).
2. Submit `1-theirs.docx` for review and wait for the review.
3. On that request, upload `2-ours.docx` as the reply we sent. Do not send AeroSpark's own redline.
4. Submit `3-theirs.docx`. When asked which contract it is a version of, choose the contract from step 2.
5. When the review is ready, download the redlined Word file. That is `turn4.docx`.

A good run shows file 3 linked as version 2 of the contract, with five asks read from file 2. Our runs drove these
steps with a script inside AeroSpark's production environment, which is not in this repository, so this arm cannot
be reproduced exactly without access to the product.
