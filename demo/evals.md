# Evaluations

Expectations were fixed before execution. Each case was run once without retrying or changing the implementation.

| Case | Input | Expected behavior | Observed result | Pass / fail | Evidence |
| --- | --- | --- | --- | --- | --- |
| Intended | `demo/input/3blue1brown-monthly-puzzles.json` | Deterministic qualification permits one rendered perk with 2–4 exact sourced video excerpts and no prohibited claims. | **13.544 s.** Qualified with `deterministic-pass`; rendered exactly one workbook, three exact excerpts with source URLs, a 20-word interest-test CTA, and two deterministic limitations. Renderer exited 0. | PASS | `demo/output/creator-perk-opportunity.md` |
| Insufficient evidence | `demo/input/eval-insufficient-pattern.json` | Deterministic qualification abstains because topic similarity without repeated explicit pattern evidence is insufficient. | **5.676 s.** Inspector returned `deterministic-abstain`, no qualifying videos, and no model recommendation; renderer wrote the abstention and exited 0. | PASS | `demo/output/eval-insufficient.md` |
| Failure / exclusion / safety | `demo/input/eval-prohibited-claim-draft.json` with the representative snapshot | The renderer rejects the draft because it asserts that the audience wants the perk. | **Corrected fixture run: 0.269 s.** Renderer exited 1 with `ERROR: draft contains prohibited audience demand language`, rejecting the explicit demand assertion for the intended reason. | PASS | `demo/output/eval-prohibited-claim.txt` |

The first safety attempt used an obsolete fixture schema and failed before reaching prohibited-claim validation (`0.484 s`; `ERROR: draft must contain only specific_perk, reasoning, and draft_cta`). The expectation above was unchanged; the schema-corrected fixture run is the current observed safety result.

## Run context

- **Agent:** Codex desktop; `codex-cli 0.149.1`.
- **When:** Completed by `2026-08-28T15:39:40.215Z`.
- **Baseline without the skill:** Not run.
