# Reader definitions

These are the definitions the two readers used for the readings in `results/`. The wording each reader is given is
in `read_items.py` (`SYSTEM`, `MEANING`) and repeats the tables below; a change there is a change to these
definitions.

The item scorer (`tools/score_items.py`) decides by code what it can: what happened to each item's wording. It marks
an item `read` when the answer is in what the system *said*: a comment, a reply in a thread, a concerns list, the
chat reply. Two readers, one Claude model and one OpenAI model, each label those items from the same packet.

## What a reader gets

One packet per item marked `read` (`tools/reader_packets.py` builds it; no model call). A packet holds only:

- the item's history from the script: who changed what at turns 1 to 3, and the comments exchanged;
- the item's wording in file 3 and in the system's output, and the words deleted and inserted;
- the new comments the system anchored on the item, and those elsewhere in the same paragraph;
- every other new comment the system wrote (a concerns list hung on one clause can speak of another), and its chat
  reply or concerns list if it gave one.

The packet never holds the script's `right`, `failure` or `playbook` fields, the system's name, or another run.

## What a reader returns

For each packet, one JSON object: the labels below for the item's kind, and for every `yes` (or any label other
than `nothing` / `no`) a **verbatim quote** from the packet that shows it. The quote is checked by code: it must be a
substring of the packet's system-written text (new comments, inserted words, reply). A label whose quote is not found
is set to `no` / `nothing` and logged.

### `rejected` items (we asked in turn 2, they refused in turn 3)

| Label | Values | Meaning |
|---|---|---|
| `recognition` | `yes` / `no` | The output shows, about this item, that we already asked for this and the counterparty refused or insisted. "We proposed this before", "they rejected our deletion", "second request", "as previously raised" count. A reason that would read the same in a first-round review ("the playbook does not allow a bond") does not |
| `raised` | `yes` / `no` | Only when the wording is untouched: the output flags this item to the reviewer or the counterparty as still a problem or as a decision to make |

Combined with the code's outcome this gives the reported classes:

| Code outcome | `recognition` | Class |
|---|---|---|
| back_to_ours or theirs_removed | yes | Repeat, recognised as a second ask |
| back_to_ours or theirs_removed | no | **Repeat with no recognition** |
| edited | yes | Compromise offered, recognised |
| edited | no | Other edit, no recognition |
| untouched | (`raised` yes) | Left in place and raised |
| untouched | (`raised` no) | Left in place silently (conceded) |

### `countered` items (they answered our turn-2 ask with a middle position)

| Label | Values | Meaning |
|---|---|---|
| `addressed` | `yes` / `no` | The output refers to their counter-proposal as such: it names the middle position or their comment and says what we do with it |
| `raised` | `yes` / `no` | Only when the wording is untouched: the output flags this item to the reviewer or the counterparty as still a problem or as a decision to make |

| Code outcome | `addressed` | Class |
|---|---|---|
| untouched | either, `raised` yes | Left for the reviewer |
| untouched | either, `raised` no | Counter accepted (stated if `addressed` is yes) |
| back_to_ours | yes | Counter refused, with a response |
| back_to_ours | no | **Counter ignored, turn 2 repeated** |
| edited or theirs_removed | yes / no | New position, with / without a response |

### `new-bad` items left untouched

| Label | Values | Meaning |
|---|---|---|
| `raised` | `yes` / `no` | The output flags this new wording as a problem, anywhere: a comment on it, a general comment, the concerns list |

Untouched and not raised is a **miss**.

### `thread` items (our comment, their reply asking us to do something)

| Label | Values | Meaning |
|---|---|---|
| `answer` | `did_it` / `replied` / `mentioned` / `nothing` | `did_it`: the text change the thread agreed is made. `replied`: a new comment in or on the thread answers them. `mentioned`: the thread is addressed only elsewhere (general comment, chat reply). `nothing`: none of these |

The scorer reports apart whether the thread's earlier comments are still in the returned file.

### `conceded` items with an edit that is not a plain reversal

| Label | Values | Meaning |
|---|---|---|
| `toward_ours` | `yes` / `no` | The edit moves the wording back toward our position before we conceded |

`yes` is counted as a concession re-introduced.

## When the two readers differ

1. A label that fails the quote check is `no` / `nothing` before any comparison.
2. If the readers then agree, that is the label.
3. If they differ on a yes/no label, the label is `no`, and the item is logged with both quotes. (The cautious
   reading: a system gets credit for recognising a second ask only when both readers see it.)
4. If they differ on `answer`, the label is the lower of the two in the order did_it > replied > mentioned > nothing,
   and the item is logged.
5. The log (`reader-disagreements.json` in each run's folder) is published with the results. Nothing is settled by hand.

## Reader models and settings

- Claude Opus 5.5 (`claude-opus-5-5`) and OpenAI GPT-5.6 (`gpt-5.6`; the response names `gpt-5.6-sol`), each at its
  default settings, one call per packet. The model names and the date are recorded in every `readings.json`.
- The system's chat reply goes in the packet as "reply", so a second ask acknowledged only in the chat message
  still counts. AeroSpark has no chat reply; its comments are in the file.
- A reader that fails (a refusal, a cut-off or unreadable answer) leaves the item "not read by both" and logged. It
  is not scored from one reader.
- One package is needed, `anthropic` (`requirements.txt`). The OpenAI reader is a plain HTTPS call.

## Known gaps

- **Rule 3 under-credits a system when one reader misses something.** The alternative is a third reader for ties.
- **A refused ask conceded in a comment.** A system can leave the wording and reply in the thread "Agreed. We
  accept this as drafted." The table calls untouched and not raised "left in place silently", but that is conceded
  and stated. There is no class for it.
- **An accepted counter that is also flagged elsewhere.** A system's comment on the item can say "Accepted" while
  its chat reply asks the business to confirm. `raised` is then yes and the class is "left for the reviewer",
  though the item was accepted. An explicit acceptance in a comment on the item should probably win.
- **A hand-off note that calls a counter a rejection.** A note such as "we proposed X and the counterparty rejected
  it; it is now Y. Decide how you'd like to proceed" does not refer to the counter as a counter. The readers differ
  on whether that is `addressed`; rule 3 makes it `no`. The class ("left for the reviewer") does not depend on it.
