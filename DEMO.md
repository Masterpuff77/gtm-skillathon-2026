# Saucefox — Creator Perk Opportunity

**Team:** Saucefox — Cristian Coc  
**Track:** `personalized-growth-engines`

## Project

**Who has the problem:** A growth operator at a creator-growth SaaS evaluating educational YouTube creators.

**The GTM problem:** Saucefox lets creators grow their audience by offering a free digital perk gated by a channel subscription or membership. But creators may not know what useful perk they could offer. Manually inspecting their content for a defensible opportunity is slow and easy to overinterpret.

**The job this skill does:** Given a sourced snapshot of 6–8 recent public videos, identify exactly one companion digital perk grounded in a repeated educational content pattern, or abstain when the evidence is insufficient.

**How it works:** A deterministic inspector must qualify the repeated pattern before the model is allowed to recommend anything. **The model cannot decide whether the evidence is strong enough.**

**Boundary:** Never claim audience demand, purchase intent, willingness to pay, novelty, availability, or commercial performance.

## Representative run

The judged path uses a committed, genuinely sourced, timestamped public YouTube snapshot—not live channel acquisition.

1. Paste the existing [`demo/seed-prompt.md`](demo/seed-prompt.md).
2. The skill writes the canonical validated result to [`demo/output/creator-perk-opportunity.md`](demo/output/creator-perk-opportunity.md).
3. Codex then opens the committed [`demo/output/creator-perk-opportunity.html`](demo/output/creator-perk-opportunity.html) presentation view automatically in the built-in browser.
4. If automatic opening fails, manually open the same HTML file; it visualizes the same representative result and evidence as the validated Markdown.
5. If the skill itself stalls or fails, the committed Markdown fallback remains authoritative.

**Result:** 3Blue1Brown → three explicit references to a recurring monthly-puzzle pattern → **Monthly Puzzle Companion Workbook**.

### Show this

- **Monthly Puzzle Companion Workbook**
- **Evidence check: Passed**
- The three source cards and exact excerpts
- The hypothetical interest-test CTA
- The snapshot limitations

**GTM use:** The result can act as a personalized acquisition hook for Saucefox: first show a creator what useful perk they could offer, then let them configure it as a free gated audience-growth mechanic.

**Genuine fallback:** If the live run stalls or fails, the committed [`demo/output/creator-perk-opportunity.md`](demo/output/creator-perk-opportunity.md) remains authoritative. It was produced by the successful offline intended run on `2026-08-28 15:36:09 UTC` in `13.544 s`; it was not reconstructed afterward. The committed HTML may still be used to visually present that genuine fallback result.

## Observed evaluations

| Case | Result | Evidence |
| --- | --- | --- |
| Intended | PASS — one perk, three exact sources | [`demo/evals.md`](demo/evals.md) |
| Insufficient evidence | PASS — deterministic abstention | [`demo/evals.md`](demo/evals.md) |
| Failure / exclusion | PASS — prohibited demand claim rejected | [`demo/evals.md`](demo/evals.md) |

**Reusable on:** Another sourced 6–8-video snapshot from one educational/tutorial creator, without changing the skill.

**Material limitation:** The result is based only on the supplied snapshot. It establishes a content pattern, not audience demand or commercial performance; existing offers outside the snapshot were not checked.
