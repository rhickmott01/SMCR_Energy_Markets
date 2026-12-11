# TODO for Rob (due Mon Dec 14, 2026, 5:00 pm)

## Only you can do these

- [ ] **Sign the Duke Community Standard**: cover page of `project_report.docx` (signature, printed name, date).
- [ ] **Write the reflection paragraph** (item 12): report §11, the red placeholder "[STUDENT TO WRITE …]". Prompts drawn from the repo history:
  1. Your first commit (Nov 5) ran the policy scenarios on a draft fleet that failed every feasibility screen. The second (Nov 27) re-anchored load and capacity to 2024 PJM data, and every scenario became feasible. What did that teach you about where a model's conclusions come from?
  2. You started with three levers that all act *inside* the model's own capital pool, then added an outside subsidy and a carbon charge. Why did "who pays" turn out to matter more than "which lever"?
  3. The fossil-only SCC charge *raised* emissions in the model. When you saw that, did you conclude something about carbon pricing, or about the model? What would you change first?
  4. The optimizer pushed every lever to its bound. How did that change your view of what an optimization can tell you when the objective has no cost term?
- [ ] **Export the AI chats** used for the project, including this Claude Code session and the earlier Copilot session credited in commit `1b01edc`.
- [x] **Diagram (item 2)**: decided to keep the generated `outputs/workflow/pjm_workflow.png`.
- [ ] **Export the report to PDF** from Word and check the page count. The target is about 8–12 pages at 1.5 spacing; I estimate 12–14 including cover and references, but could not render it here. If it's long, the easiest cuts are Figure 5 and the coding table in §6 (summarize it in two sentences instead).
- [ ] Note that `scripts/build_project_report.py` also overwrites `~/Desktop/project_report.docx` (it did this before my changes).

## Judgment calls I made after Step 0 — reviewed by Rob on 2026-12-11

All kept as implemented: (1) keep the honest "not met" surrogate result; (2) keep the five figures; (3) keep fossil-only SCC sensitivity runs; (4) $/t avoided for the subsidy only; (5) leave the legacy CV runs unused; (6) keep the subsidy-outlay output and plot. Figure 1: keep the generated workflow diagram.

1. **Surrogate criteria not met (§10).** The search was widened from 1e-3..1e3 to 1e-3..1e6, and the held-out correlation stays at about 1.00 / 0.995 at every penalty. The cause: in the pinned multivarious commit `6b4ab41`, `fit/l1.py` starts from the least-squares solution and adapts `alfa` internally (×1.2 or ÷1.1 per step), so the `L1_pnlty` argument barely changes the fit. Upstream (`182eed1`) rewrote `l1.py` and `mimo_srs.py`; `ode`, `opt` and `rvs` are unchanged, so simulations would be identical.
   - I did **not** test or install the upstream version: running freshly downloaded code was blocked in this session.
   - *Options:* (a) keep the honest "not met" report (current); (b) `git -C ../multivarious pull --ff-only`, reinstall it into `.venv`, re-run `grid_demo.py design-studies --runs 1000`, rebuild the report, and update the commit hash in the README and reference [16]; (c) ask the instructor whether reporting the measured values is acceptable.
2. **Six figures → five.** I replaced the custom bar chart with the scenario study's own cumulative-CO₂ and adequacy plots (Figure 2) to save space. The bar-chart code was removed.
3. **SCC sensitivity runs use the fossil-only charge**, at $51 and $24/t (`outputs/design_studies/policy_scenarios/scc_sensitivity.csv`). Both stay feasible but still raise CO₂ (+8.6%, +4.1%).
4. **$/t avoided is reported only for the subsidy.** The renewable floor is not counted as public money because it reallocates the model's own capital K.
5. **Legacy fixed-design CV ensembles** (`outputs/cv_*`, `outputs/smoke`) were not re-run at the new e_F. They are no longer reported in `docs/results.md` or the report.
6. **Subsidy outlay** was added as a 21st diagnostic y[20] and a one-entry plot (`subsidy_outlay.png`).

## Things I could not access

- **PJM Data Miner API** (401 without credentials): needed only to replace the synthetic energy-price proxy with real LMPs. Not needed for this submission.
- **PwC OBBBA summary** (403 to automated access). The Cravath memo was used instead for the §45Y/§48E phase-out schedule.
- **PJM 2024 marginal-fuel percentages** (slide 21 is a chart without readable values). The report says only that gas is the dominant marginal fuel.
