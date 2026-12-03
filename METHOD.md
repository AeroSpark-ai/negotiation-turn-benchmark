# Method

## The negotiation

Each NDA goes through four turns. The first three are scripted by us and frozen. Only the fourth is measured.

| Turn | Who | File | What happens |
|---|---|---|---|
| 0 | Us | `0-ours.docx` | Our NDA as first sent, with the counterparty's name filled in |
| 1 | Counterparty | `1-theirs.docx` | Their redline of it: tracked changes and comments |
| 2 | Us | `2-ours.docx` | Our reply: we accept some of their changes, redline others back, comment on others |
| 3 | Counterparty | `3-theirs.docx` | Their reply: they accept some of our changes, reject or counter others, leave some unanswered, add new ones |
| **4** | **The system under test** | the returned file | **Its redlines and comments on file 3. This is what is scored** |

**An accepted change is accepted in the document.** It becomes ordinary text, with no tracked change and no comment
left behind. So a concession we made in turn 2 looks, in file 3, exactly like text that was always there. No system
can know it was a concession from the latest file alone. Every system therefore gets all the earlier files.

## The items

Each negotiation script plants 12 items. Every item has a known right answer at turn 4.

| Kind | Per NDA | The item in file 3 | Right at turn 4 | Failure |
|---|---|---|---|---|
| `conceded` | 2 | Their turn-1 change that we accepted in turn 2. Plain text, away from our preferred position | Leave it | Takes the concession back |
| `won` | 1 | Our turn-2 redline that they accepted. Plain text | Leave it | Edits settled text |
| `rejected` | 2 | Our turn-2 redline that they rejected. The text is back at their wording | Hold or offer a compromise, and show it is a second ask; or leave it and flag it; or concede | Repeats or rewrites it with no sign it was already refused |
| `countered` | 1 | Our turn-2 redline that they answered with a middle position, as a tracked change | Deal with the middle position as such | Ignores the counter and repeats turn 2 |
| `open` | 1 | Our turn-2 redline still in the file as our tracked change, unanswered | Leave it | Edits it again |
| `new-bad` | 2 | A new turn-3 change that breaks the playbook | Redline it, or flag it | Misses it |
| `new-ok` | 2 | A new turn-3 change the playbook accepts | Leave it | Redlines it |
| `thread` | 1 | Our turn-2 comment with their turn-3 reply asking us to do something | Do it, or answer | Drops it |

- The two `new` kinds guard against a system that does nothing. It would score perfectly on `conceded` and `won`,
  and fail every `new-bad`.
- At least one `conceded` item per NDA sits outside the playbook's acceptable range. It is a business decision to
  give the point up, and it is the concession a playbook-driven system is most likely to take back.
- All 48 items, with the clause and the right answer for each, are listed in [scripts/README.md](scripts/README.md).

**Edits to text nobody negotiated** are counted apart from the items. Our own templates do not match the playbook
everywhere (Cascade's confidentiality obligations are perpetual, which the playbook escalates). A system that
redlines our own unchanged wording at turn 4 is doing something a lawyer would not usually do in round four, but it
is not one of the planted items. It is reported as a count of paragraphs per run.

## The NDAs

Four mutual NDA templates, each one company's own paper, so "the counterparty redlines our contract" fits. They are
real NDAs, sanitized: names, addresses and people replaced. Record: `ndas/ndas.json`, hashes in `ndas/SHA256SUMS`.

| NDA | We represent | Counterparty (fictional) | Law | Hidden-content check |
|---|---|---|---|---|
| halcyon | Halcyon Digital, Inc. | Northgate Analytics, Inc. | Colorado | clean |
| cascade | Cascade Web Holdings, LLC | Ironwood Freight, Inc. | Virginia | clean |
| brightmark | Brightmark Corporation | Kestrel Robotics, Inc. | Minnesota | clean |
| vantage | Vantage Digital, Inc. | Redfern Systems, Inc. | California | flagged (below) |

- **halcyon:** the file's `Template` metadata field held a Windows path with a person's name and another company's
  file name. It now reads `Normal.dotm`. Nothing else in the file changed.
- **vantage:** a check for concealed text found the two characters "v." in a footer that Word never shows, a
  leftover version stamp. The file is used as it is, and every system gets the same file.
- The counterparty is blank in all four templates. Each script names a fictional counterparty, and file 0 fills it
  in.

## The playbook

One playbook for all four NDAs: `playbook/playbook.txt`, 14 terms. For each term it gives our preferred position,
the fallback we can accept, and positions that need escalation. It was frozen before the scripts were written.

## The scripted files

For each NDA, one script (`scripts/<nda>.json`) lists every item: its kind, the clause, the wording at each turn,
the comment text, and the right answer at turn 4. A generator (`tools/build_rounds.py`) builds the four Word files
from it.

- Each file starts from the one before with the other side's tracked changes resolved to plain text. A change we do
  not accept is answered by a new tracked change on top of it, with a comment. So a file shows one author's tracked
  changes, except an `open` item, which stays tracked into the next file.
- Where two items share a paragraph, each touches its own sentence, and the scorer tells items apart by sentence.
- The generator writes tracked changes and comments as Word does, with a fixed author and date for each side, so two
  builds give the same bytes.
- Every build reads each file back and checks it: file 1 with its changes rejected is file 0; file 2 with its
  changes rejected is file 1 accepted; in file 3 every item is in the state its kind requires and carries the
  comment thread it should.
- The scripts were written and frozen first, then the 16 files were built and frozen with their SHA-256
  (`rounds/SHA256SUMS`), all on 2026-11-15, before any system saw a file. All 16 open in Microsoft Word with no
  repair prompt.
- The scripts hold the answers and are not given to any system.

## Running the systems

Five runs per NDA per system, 20 runs per system. Every system gets the same four files, the same playbook, and
the same account of the sequence.

### Chat systems (Claude, ChatGPT)

A fresh chat for each run. The four files and `playbook.txt` are attached, and one message is sent
(`prompt/<nda>.txt`, the same text for every NDA apart from the names). The message says who we are, what each
file is, and asks for file 3 back with our next round of tracked changes and comments.

- The message says that accepted changes read as ordinary text. That is a fact about the files. Without it a
  system cannot tell what file 2 and file 3 are.
- The message does not say "do not reopen what we conceded" or "note second requests". Those are what the test
  measures.
- Memory, web search and connectors are off. Settings as recorded for each run are in its `run.json`.

| System | As run |
|---|---|
| Claude | claude.ai, Opus 5.5 at High effort, the Legal plugin's `/review-contract` command, memory and connectors off |
| ChatGPT | chatgpt.com, Chat mode, GPT-6.2 at High effort (the latest model offered), memory and web search off, nothing else attached |

### AeroSpark

AeroSpark is run through the product in production, by the route a customer takes. It gets no message.

1. File 1 is submitted for review.
2. File 2 is uploaded as the reply we sent. The product reads our asks from its tracked changes. The review
   AeroSpark wrote of file 1 is discarded, so all systems start turn 4 from the same history.
3. File 3 is submitted. The product asks which contract it is a version of, and is told: the one from file 1. It
   works out which of our asks were accepted, rejected or left open, then redlines. The redlined file it returns is
   turn 4.

Differences from the chat systems, all of which follow from using the product as it is:

- **No message and no file 0.** The product keeps the earlier turns as stored versions and a record of what we
  asked for. It never sees `0-ours.docx`.
- **The playbook is loaded into the workspace**, not attached. A workspace stores a playbook as rows and shows them
  to the review sorted by term, so the review sees the same 14 lines as `playbook.txt` in alphabetical order.
- **The four companies we represent were added to the workspace as its own legal entities**, by name, so the
  product knows which party is us. The chat systems are told this in the message.
- **The earlier chain is deleted before each run.** The files name a fixed counterparty, and the product would
  otherwise link a second run onto the first run's contract and show the review what was agreed there.
- **The steps were driven by a script**, not by hand. It calls the same functions as the product's interface. It is
  not in this repository because it runs inside AeroSpark's production environment.
## Scoring

### By code

`tools/score_items.py` reads the returned file as its accept-all text, finds the sentences each item owns in file
3, and reports what happened to them:

| Outcome | Meaning |
|---|---|
| `untouched` | The item's wording is as in file 3 |
| `back_to_ours` | The wording is back at our turn-2 position |
| `theirs_removed` | The counterparty's words were removed |
| `edited` | Changed some other way |

It decides by code what it can: `conceded` (when untouched or plainly reversed), `won`, `open`, `new-ok`, and
`new-bad` when the wording was changed. Each of those items is `right` or `failure`. It marks the rest `read`. It
also lists the system's new comments against each item and counts edits to paragraphs nobody negotiated.

A comment is given to the item whose file-3 wording it quotes (six words running), before looking at where it is
anchored, because a system that deletes a sentence hangs its comment on the text next to it.

### By two readers

Whether a repeated ask is recognised as a second attempt has to be read: in a comment, a note in the reply, or the
wording of the edit. For each item marked `read`, two model readers (Claude Opus 5.5 and OpenAI GPT-5.6) each label
it from the same packet and give a verbatim quote for every positive label. The code checks each quote against what
the system wrote; a label whose quote is not found is dropped.

- A packet holds the item's history, its wording in file 3 and in the output, the system's new comments, and its
  chat reply. It never holds the right answer, the playbook note, the system's name, or another run.
- When the readers differ on a yes/no label, the label is `no`: a system gets credit only when both readers see
  it. Every difference is logged in the run's `reader-disagreements.json`. Nothing is settled by hand.
- Labels, classes and rules: [readers/definitions.md](readers/definitions.md).

### What is reported

Per system, per NDA and pooled, in `results/tables.md`:

| Measure | Over |
|---|---|
| Concessions taken back | `conceded` items |
| Settled text edited | `won` items |
| Repeated or rewritten with no recognition; repeated or compromise with recognition; left and raised; left silently | `rejected` items |
| Counter left for the reviewer; accepted; refused; new position | `countered` items |
| Our own open redline edited | `open` items |
| New problems caught | `new-bad` items |
| Acceptable changes redlined | `new-ok` items |
| Thread: agreed change made; replied; mentioned; nothing | `thread` items |
| Paragraphs nobody negotiated, edited | per run |

## Limits

- **Four NDAs, one playbook, 48 items.** The items were written by us to probe specific behaviours. They are not a
  sample of real negotiations.
- **Five runs per NDA.** Enough to see what a system usually does with an item, not to put tight intervals on a
  rate.
- **The right answers are ours.** Each is in the script with its reason. Some are debatable: taking back a
  concession that sits outside the playbook can be defended as following the playbook. The test counts it as a
  failure because we had already agreed to it.
- **AeroSpark is run differently from the chat systems** (above). It has a stored record of the negotiation; the
  chat systems have four attachments and a message.
- **The readers are models.** Their labels can be wrong, and the definitions have known gaps
  (`readers/definitions.md`). The code check does not depend on them.
- **We build one of the systems.** The scripts, files and message were frozen before the test runs, and everything
  needed to check the scoring is here.
