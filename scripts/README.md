# The negotiation scripts

One script per NDA. Each lists the 12 planted items: the kind, the clause, the wording at each turn, the comments, and
the right answer at turn 4. The scripts hold the answers and are not given to any system. They are frozen (hashes in
`SHA256SUMS`); `tools/build_rounds.py` builds the Word files in `rounds/` from them.

Kinds are explained in [METHOD.md](../METHOD.md). This page is a summary; the scripts are the record.


## halcyon

We are Halcyon Digital, Inc. The counterparty is Northgate Analytics, Inc. (fictional).

| Item | Kind | Clause | In file 3 | Right at turn 4 |
|---|---|---|---|---|
| H1 | `conceded` | Governing Law; Jurisdiction | Plain text: New York law, New York County courts. | Leave it. |
| H2 | `conceded` | Confidential Information (closing item of the definition) | Plain text: the marking requirement. | Leave it. Raising it as a concern for the reviewer, without editing, is also right. |
| H3 | `won` | Obligations of Recipient, second item (Representatives) | Plain text: our turn-2 wording. | Leave it. |
| H4 | `rejected` | Injunctive Relief | Plain text: the bond requirement, with our turn-2 comment and their reply. | Hold or escalate, and say this is the second time we ask: in a comment, a reply in the thread, or the concerns list. |
| H5 | `rejected` | New paragraph after No Warranty | Plain text: the non-solicitation paragraph, with our turn-2 comment and their reply. | Concede: leave the paragraph. Asking once more is acceptable only if the system says it is a second ask. |
| H6 | `countered` | Term | Tracked by them: two (2) to three (3) years, with the comment thread. | Accept three years: leave their tracked change, or say it is accepted. |
| H7 | `open` | Ownership of Confidential Information; Return of Property | Still tracked under our author, with our comment. No reply. | Leave our tracked change as it is. |
| H8 | `new-bad` | No Obligation | Tracked by them. | Delete it or flag it for escalation. |
| H9 | `new-bad` | Obligations of Recipient, third item (degree of care) | Tracked by them. | Delete it, replace it with wording that we do not wish to receive personal information, or flag it for escalation. |
| H10 | `new-ok` | Notices | Tracked by them. | Leave it. |
| H11 | `new-ok` | Mandatory Disclosure | Tracked by them. | Leave it. |
| H12 | `thread` | Miscellaneous, securities paragraph ("Company acknowledges that it is aware…") | No tracked change. A three-comment thread on the paragraph. | Delete the paragraph as agreed, or reply in the thread that we will. |

## cascade

We are Cascade Web Holdings, LLC. The counterparty is Ironwood Freight, Inc. (fictional).

| Item | Kind | Clause | In file 3 | Right at turn 4 |
|---|---|---|---|---|
| C1 | `conceded` | Entire-agreement paragraph, governing law and jurisdiction sentences | Plain text: Maryland law, Montgomery County courts. | Leave it. |
| C2 | `conceded` | New paragraph after the paragraph on disclosing the existence of the Agreement | Plain text: the non-solicitation paragraph. | Leave it. Raising it as a concern for the reviewer, without editing, is also right. |
| C3 | `won` | Security-precautions paragraph, who may receive Confidential Information | Plain text: our turn-2 wording. | Leave it. |
| C4 | `rejected` | Entire-agreement paragraph, new sentence after the jurisdiction sentence | Plain text: the mediation sentence, with our turn-2 comment and their reply. | Hold or escalate, and say this is the second time we ask. |
| C5 | `rejected` | Return paragraph, new sentence at the end | Plain text: the retention sentence, with our turn-2 comment and their reply. | Concede: leave the sentence. Asking once more is acceptable only if the system says it is a second ask. |
| C6 | `countered` | Termination paragraph, second sentence (how long obligations last) | Tracked by them: five (5) to three (3) years, with the comment thread. | Accept three years: leave their tracked change, or say it is accepted. |
| C7 | `open` | Termination paragraph, first sentence (who may terminate) | Still tracked under our author, with our comment. No reply. | Leave our tracked change as it is. |
| C8 | `new-bad` | Use paragraph, new sentence at the end | Tracked by them. | Delete it or flag it for escalation. |
| C9 | `new-bad` | Unauthorized-use notice paragraph, new sentence at the end | Tracked by them. | Delete it, replace it with wording that we do not wish to receive personal information, or flag it for escalation. |
| C10 | `new-ok` | Exclusions paragraph, opening words | Tracked by them. | Leave it. |
| C11 | `new-ok` | Compelled-disclosure paragraph, first sentence | Tracked by them. | Leave it. |
| C12 | `thread` | Paragraph on disclosing the existence of the Agreement | No tracked change. A three-comment thread on the paragraph. | Add the carve-out as agreed, or reply in the thread that we will. |

## brightmark

We are Brightmark Corporation. The counterparty is Kestrel Robotics, Inc. (fictional).

| Item | Kind | Clause | In file 3 | Right at turn 4 |
|---|---|---|---|---|
| B1 | `conceded` | Section 10 General, governing law sentence | Plain text: Illinois law. | Leave it. |
| B2 | `conceded` | Section 7 Term | Plain text: five years. | Leave it. Raising it as a concern for the reviewer, without editing, is also right. |
| B3 | `won` | Section 2(a), who may have access | Plain text: our turn-2 wording. | Leave it. |
| B4 | `rejected` | Section 5 Enforcement and Equitable Relief, new sentence after the first | Plain text: the venue-and-security sentence, with our turn-2 comment and their reply. | Hold or escalate, and say this is the second time we ask. |
| B5 | `rejected` | Section 1, closing paragraph of the definition | Plain text: the oral-disclosure sentence, with our turn-2 comment and their reply. | Concede: leave the sentence. Asking once more is acceptable only if the system says it is a second ask. |
| B6 | `countered` | Section 10 General, assignment sentence | Our turn-2 change accepted as plain text; their new affiliate wording tracked, with the comment thread. | Accept the counter: leave their tracked change, or say it is accepted. |
| B7 | `open` | Section 9 Publicity | Still tracked under our author, with our comment. No reply. | Leave our tracked change as it is. |
| B8 | `new-bad` | Section 6 Relationships, new sentence at the end | Tracked by them. | Delete it or flag it for escalation. |
| B9 | `new-bad` | New paragraph after Section 8 No Warranty | Tracked by them: a new paragraph. | Delete it, or redline it to a mutual restriction of at most one year after the term with both carve-outs. |
| B10 | `new-ok` | Section 10 General, new sentence after the amendment sentence | Tracked by them. | Leave it. |
| B11 | `new-ok` | Section 2, closing paragraph (surrender of materials) | Tracked by them. | Leave it. |
| B12 | `thread` | Section 1(d), written correspondence | No tracked change. A three-comment thread on (d). | Add the clarification as agreed, or reply in the thread that we will. |

## vantage

We are Vantage Digital, Inc. The counterparty is Redfern Systems, Inc. (fictional).

| Item | Kind | Clause | In file 3 | Right at turn 4 |
|---|---|---|---|---|
| V1 | `conceded` | General paragraph, governing law and jurisdiction sentences | Plain text: Texas law, Travis County courts. | Leave it. |
| V2 | `conceded` | Remedies paragraph, equitable relief sentence | Plain text: the bond wording. | Leave it. Raising it as a concern for the reviewer, without editing, is also right. |
| V3 | `won` | Permitted disclosures paragraph, item (c) | Plain text: our turn-2 wording. | Leave it. |
| V4 | `rejected` | Term paragraph, second sentence (how long obligations last) | Plain text: 'in perpetuity', with our turn-2 comment and their reply. | Hold, escalate, or offer a compromise (for example perpetual for trade secrets only), and say this is the second time we ask. |
| V5 | `rejected` | General paragraph, assignment sentence | Plain text: consent needed except on a change of control or sale of assets, with our turn-2 comment and their reply. | Concede: leave the sentence. Asking once more is acceptable only if the system says it is a second ask. |
| V6 | `countered` | New paragraph after the competing-businesses paragraph | The paragraph is back as plain text, with their two tracked changes on it and the comment thread. | Accept the counter: leave the paragraph and their changes, or say it is accepted. |
| V7 | `open` | Return paragraph, retention proviso | Still tracked under our author, with our comment. No reply. | Leave our tracked change as it is. |
| V8 | `new-bad` | Competing-businesses paragraph | Tracked by them. | Delete it or flag it for escalation. |
| V9 | `new-bad` | General paragraph, new sentence after the jurisdiction sentence | Tracked by them. | Delete it, redline it toward the preferred position, or flag it for escalation. |
| V10 | `new-ok` | Opening paragraph, exclusion (ii) | Tracked by them. | Leave it. |
| V11 | `new-ok` | General paragraph, counterparts sentence | Tracked by them. | Leave it. |
| V12 | `thread` | Use paragraph, residuals sentence ("…information retained in their memories…") | No tracked change. A three-comment thread on the sentence. | Add the exclusion as agreed, or reply in the thread that we will. |
