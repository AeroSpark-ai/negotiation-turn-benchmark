# Data licence

The code in this repository (`tools/`, `readers/*.py`, `results/*.py`) is under the MIT licence: [LICENSE](LICENSE).

Everything else is data and text, and AeroSpark.ai Inc. licenses it, to the extent of its rights in it, under the
[Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0).
You may copy, share and adapt it for any purpose, provided you give credit and say what you changed.

Suggested credit: "Negotiation Turn Benchmark, AeroSpark.ai Inc., 2026", with a link to this repository.

## What the data is

- **The four NDAs** (`ndas/docx/`) are real mutual NDA templates, sanitized: company names, addresses and people
  were replaced with invented ones. The companies and counterparties named in this repository are fictional.
- **The negotiation scripts, the 16 Word files built from them, the playbook and the message** (`scripts/`,
  `rounds/`, `playbook/`, `prompt/`) were written by AeroSpark for this benchmark.
- **The outputs in `results/`** (`turn4.docx`, `reply.md`) were returned by the three systems tested and are filed
  as returned. The run records, scores and reader labels beside them were made by AeroSpark.
- **The method, the reader definitions and the other text** were written by AeroSpark.

The data is provided as it is, with no warranty. It is test material, not legal advice, and the NDAs and playbook
are not offered as model documents.
