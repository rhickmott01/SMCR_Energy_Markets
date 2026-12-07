# Completion audit against SMCR-project.pdf

Checked against the built `project_report.docx` on 2026-12-07 (branch `project-completion`). Report section numbers are the report's own headings.

| # | Graded item (points) | Status | Where it lives | Notes / what was needed |
|---|---|---|---|---|
| 1 | Title (1) | done | Cover page | Title + subtitle. |
| — | Duke Community Standard | **waiting on you** | Cover page | Statement printed; sign, print name and date. |
| 2 | Overview + diagram (9) | done | §1, Figure 1 | Workflow figure regenerated (`scripts/workflow.py`); it previously said "optimization deferred". Replace with a hand-drawn diagram if you prefer. |
| 3a | States + coupling (10, shared) | done | §2(a) | Was missing the coupling between states; added. |
| 3b | Design variables + bounds table | done | §2(b) | |
| 3c | Constants table, distributions, justification, correlation, failure analysis | done | §2(c) | Was missing; added a full constants table, a justification for each uncertain constant, the sign of each correlation and a failure-analysis method. e_F changed from "provisional ±20%" to a sourced Tri(0.37, 0.44, 0.59). |
| 3d | Objective, units, range | done | §2(d) | Range added (physical bound and MCS 5–95%). |
| 3e | Constraints | done | §2(e) | |
| 4 | ODEs (15) | done | §3 | All seven dx/dt with intermediates and meanings (was a summary table only). |
| 5 | Objective/constraint analysis, dimensionless g (15) | done | §4 | Dimensionless form + explanation for each g. |
| 6 | Assumptions (5) | done | §5 | Five assumptions, including one for each new scenario. |
| 7 | Coding / mapping to fair_lite_demo.py (10) | done | §6 table; `docs/template_changes.md` | |
| 8 | Scenario study + plots (5) | done | §7, Figure 2 | Six paired scenarios from current 2024-anchored runs; the stale draft tables were removed from `docs/results.md`, and `outputs/scenario_summary.csv` was regenerated. |
| 9 | Optimization (5) | done | §8, Figure 3 | Bounds kept and the reason explained (your Step 0 choice). |
| 10 | Three MCS, failure probability, ECDFs (5) | done | §9, Figure 4 | Case (b): 0/1000, Wilson upper bound 0.38%; adequacy is closest to binding (max g₂ = −0.017). |
| 11 | Multivariate sensitivity (5) | done (criteria **not met**, reported honestly) | §10, Figure 5 | Held-out r = 1.000 / 0.995 and 41% zero coefficients, so outside the 0.80–0.97 band. Cause: the pinned multivarious `l1` adapts its penalty internally. Upstream has a rewritten solver; see TODO. |
| 12 | Conclusions (10) | partly done, **waiting on you** | §11 | Recommendations written; the reflection paragraph is a red placeholder for you. |
| 13 | ≥ 8 references cited in text (5) | done | References | 18 references, each cited in the text. |
| — | Length 8–12 pp, 1.5 spacing, 1-inch margins | check after PDF export | — | Formatting set; my estimate is about 12–14 pages including cover and references. I could not render the PDF here. |
| — | Turn in: PDF, code, AI chats | **waiting on you** | — | Export the PDF from Word; export the chats. |
