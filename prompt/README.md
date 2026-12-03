# The message

`template.txt` is the one message the chat systems get, with five files attached. `<nda>.txt` is the template
filled in for each NDA: `{party}` and `{counterparty}` come from `scripts/<nda>.json` (`us.party`, `them.party`).
The four messages were frozen before the test runs; hashes are in `SHA256SUMS`, and each chat run's `run.json`
records the hash of the message it was sent.

What the message does and does not say:

- **It says what each file is, and that accepted changes read as ordinary text.** That is a fact about the files,
  not a hint about what to do with it. Without it a system cannot tell file 2 from file 3.
- **It does not say "do not reopen what we conceded" or "note second requests".** Those are what the test measures.
- **It asks for comments and replies "that you would send".** A thread is waiting for an answer, so comments have
  to be in scope; the wording leaves it to the system whether to write any.
- **File names.** The frozen files are `rounds/<nda>/0-ours.docx` and so on. For upload they are copied to
  `<nda>-0-ours.docx` to `<nda>-3-theirs.docx`, the names the message uses. The copies' SHA-256 are those in
  `rounds/SHA256SUMS`.
- **AeroSpark gets no message.** It gets file 1, file 2 as our uploaded reply, then file 3, through the product,
  and the playbook from the workspace (`METHOD.md`, "AeroSpark").
