---
name: creator-perk-opportunity
description: Qualifies a sourced snapshot of recent educational creator videos, then produces one evidence-backed companion digital perk or abstains. Use when a creator-growth or monetization operator wants a reviewable perk opportunity without audience-demand claims.
---

# Creator perk opportunity

## Input

Use the committed JSON snapshot named by the prompt. It must contain 6–8 public videos from one educational creator, with source URLs, publication dates, a genuine retrieval timestamp, and short exact source excerpts. Use the output path named by the prompt.

## Steps

1. Run the offline inspector:
   `python .agents/skills/creator-perk-opportunity/scripts/perk_pipeline.py inspect --input <snapshot>`
2. Treat its decision as final. Do not independently qualify, upgrade, or reinterpret the evidence.
3. If the decision is `abstain`, run the renderer without a draft:
   `python .agents/skills/creator-perk-opportunity/scripts/perk_pipeline.py render --input <snapshot> --output <output>`
4. If the decision is `qualified`, write one small JSON draft beside the output using these exact fields:
   `specific_perk` with `name`, `format`, and `description`; `reasoning`; `draft_cta`.
5. Use one allowed format: `downloadable-workbook`, `interactive-notebook`, `annotated-solution-guide`, `practice-pack`, `template`, or `checklist`.
   Frame `draft_cta` as a hypothetical interest test of at most 35 words, beginning with `Would you use`, `Would this be useful`, or `Interested in`, and ending with a question mark. Do not imply that the perk already exists.
6. Run the renderer with `--draft <draft-path>`. If validation rejects the draft, revise only the rejected field and retry once.
7. Report the final output path and whether the deterministic decision was qualified or abstain.

## Rules

- Use only the committed snapshot. Make no network request in the judged path.
- Never decide whether evidence is sufficient; the script owns qualification.
- Recommend exactly one companion digital perk, never a product portfolio.
- Never claim that an audience wants, needs, requested, will buy, or will pay for anything.
- Never claim novelty or unavailability. Never infer commercial demand or performance.
- Use 2–4 supporting videos selected by the renderer; do not invent or rewrite evidence.
- Stop at a reviewable draft CTA. Do not publish, send, sell, or modify another system.
- If the script reports invalid input or the renderer still rejects the single retry, report the error and stop.

## Done when

The renderer has written one validated Markdown artifact containing either exactly one perk or an abstention, deterministic confidence, a short qualification reason, exact sourced evidence, concise reasoning, one draft CTA when qualified, and deterministic limitations derived from the snapshot.
