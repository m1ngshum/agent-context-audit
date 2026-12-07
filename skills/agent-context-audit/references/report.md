# Reproducible handoff

Start with the edits made, exact net bytes and observed outcomes per task. Separate decisions supported by code inspection, mutation witnesses and controlled comparisons. Report material limits alongside each decision.

| Evidence | Include |
|---|---|
| Scope and inventory | Audited repositories/commits, loaders, user role, invocation mode, exclusions, clean and overlay counts/bytes separately, all file hashes and claim rows with exact source lines. |
| Dispositions | Before/after path and byte delta, retained authority, independent consumers, reason for deletion or retention, outstanding unverified and unconverted claims. Identify bundle vs individual evidence. |
| Mechanical enforcement | Rule ID, check entry point, common implementation revision, mutation/recovery receipts, expected failure and scope of verification. |
| Study registration | Time and digest of frozen files, baseline/condition revisions and tree diffs, task prompts, stress probes, rubric, decision gates, model/runner/judge settings, randomization policy and tool versions. |
| Run ledger | Every opaque ID, task and replicate, condition mapping after unblinding, eligibility, all scores, judge/probe reasons, patch and built-artifact hashes, failures, excluded pilots and corrections. |
| Exposure | Per-run injected, invoked, opened and metadata bytes, snippets, truncation, token cost if observed, reconstruction check, missing telemetry, full never-opened list and separately never-delivered list. |
| Decision and limits | Per-task A/B/C scores and medians, registered margin, floor, adequacy/critical controls, disagreements, failed or inconclusive cells, consumer validation and candidate revisions. Record which builds, tests, deployment or hosted checks actually ran. |

Record exact replay commands, environment constraints and required inputs alongside a digest manifest of private receipts. Keep raw prompts, local paths, transcripts and artifacts scoped to the approved audience. Share redacted summaries or logical paths when appropriate. Another operator should be able to reconstruct assignments, verify byte counts and tree integrity, rerun probes and recompute scorecards from the frozen inputs. Fresh model outputs may differ.

Before applying edits, reconcile every inventory path against the dispositions, count unresolved claims, and rerun affected normal checks and consumer tests on the candidate. Zero opens alone never justify deleting a document. Independently loaded, injected, rarely invoked, operator-facing and product content can still be required.
