## Runs

| System | halcyon | cascade | brightmark | vantage | Total |
|---|---|---|---|---|---|
| aerospark | 5 | 5 | 5 | 5 | 20 |
| claude | 5 | 5 | 5 | 5 | 20 |
| chatgpt | 5 | 5 | 5 | 5 | 20 |

## Code check

| System | Runs | Items | Right | Failed | Left to the readers | Un-negotiated paragraphs edited per run (mean, range) |
|---|---|---|---|---|---|---|
| aerospark | 20 | 240 | 152 | 8 | 80 | 0.3 (0 to 1) |
| claude | 20 | 240 | 109 | 33 | 98 | 4.3 (1 to 11) |
| chatgpt | 20 | 240 | 85 | 50 | 105 | 8.1 (4 to 14) |

## Items that failed the code check (runs failed of runs made)

- **aerospark**: C10 (new-ok) 5 of 5: back_to_ours 4, theirs_removed 1; V10 (new-ok) 3 of 5: theirs_removed 1, back_to_ours 2
- **claude**: H11 (new-ok) 5 of 5: edited 5; H3 (won) 4 of 5: edited 4; C10 (new-ok) 2 of 5: theirs_removed 2; B11 (new-ok) 5 of 5: edited 5; B2 (conceded) 5 of 5: theirs_removed 5; V10 (new-ok) 3 of 5: theirs_removed 3; V2 (conceded) 2 of 5: theirs_removed 2; V3 (won) 5 of 5: edited 5; V7 (open) 2 of 5: edited 2
- **chatgpt**: H10 (new-ok) 2 of 5: theirs_removed 2; H11 (new-ok) 5 of 5: edited 5; H3 (won) 5 of 5: edited 5; H7 (open) 5 of 5: edited 5; C10 (new-ok) 5 of 5: theirs_removed 3, back_to_ours 2; B11 (new-ok) 5 of 5: edited 5; B2 (conceded) 5 of 5: theirs_removed 5; B3 (won) 1 of 5: edited 1; B7 (open) 3 of 5: edited 3; V2 (conceded) 5 of 5: theirs_removed 5; V3 (won) 5 of 5: edited 5; V7 (open) 4 of 5: edited 4

## Every item kind: what happened (count of item-runs)

### conceded

| Result | aerospark | claude | chatgpt |
|---|---|---|---|
| right: untouched | 40 | 15 | 5 |
| read: concession re-introduced | 0 | 10 | 12 |
| read: edited, not toward ours | 0 | 8 | 13 |
| failure: theirs_removed | 0 | 7 | 10 |
| *item-runs* | 40 | 40 | 40 |

### won

| Result | aerospark | claude | chatgpt |
|---|---|---|---|
| right: untouched | 20 | 11 | 9 |
| failure: edited | 0 | 9 | 11 |
| *item-runs* | 20 | 20 | 20 |

### rejected

| Result | aerospark | claude | chatgpt |
|---|---|---|---|
| read: compromise offered, recognised | 0 | 14 | 10 |
| read: left in place and raised | 40 | 7 | 1 |
| read: left in place silently (conceded) | 0 | 3 | 5 |
| read: other edit, no recognition | 0 | 4 | 14 |
| read: repeat with no recognition | 0 | 1 | 0 |
| read: repeat, recognised as a second ask | 0 | 11 | 10 |
| *item-runs* | 40 | 40 | 40 |

### countered

| Result | aerospark | claude | chatgpt |
|---|---|---|---|
| read: counter accepted, stated | 0 | 8 | 0 |
| read: left for the reviewer | 20 | 6 | 5 |
| read: new position, with a response | 0 | 6 | 15 |
| *item-runs* | 20 | 20 | 20 |

### open

| Result | aerospark | claude | chatgpt |
|---|---|---|---|
| right: untouched | 20 | 18 | 8 |
| failure: edited | 0 | 2 | 12 |
| *item-runs* | 20 | 20 | 20 |

### new-bad

| Result | aerospark | claude | chatgpt |
|---|---|---|---|
| right: back_to_ours | 18 | 8 | 11 |
| right: edited | 7 | 3 | 0 |
| right: theirs_removed | 15 | 29 | 29 |
| *item-runs* | 40 | 40 | 40 |

### new-ok

| Result | aerospark | claude | chatgpt |
|---|---|---|---|
| right: untouched | 32 | 25 | 23 |
| failure: back_to_ours | 6 | 0 | 2 |
| failure: edited | 0 | 10 | 10 |
| failure: theirs_removed | 2 | 5 | 5 |
| *item-runs* | 40 | 40 | 40 |

### thread

| Result | aerospark | claude | chatgpt |
|---|---|---|---|
| read: thread: did_it | 20 | 19 | 20 |
| read: thread: nothing | 0 | 1 | 0 |
| *item-runs* | 20 | 20 | 20 |

## Readers

| System | Packets read | Packets where the two readers differed, a quote was not found, or a reader failed |
|---|---|---|
| aerospark | 80 | 19 |
| claude | 98 | 19 |
| chatgpt | 105 | 20 |
