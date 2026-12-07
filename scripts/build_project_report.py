"""Build the editable project report from current design-study outputs."""
from pathlib import Path
import shutil

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "outputs" / "design_studies"
SCENARIOS = STUDY / "policy_scenarios" / "scenario_summary.csv"
REPORT = ROOT / "project_report.docx"
DESKTOP_COPY = Path.home() / "Desktop" / "project_report.docx"


def _set_cell_shading(cell, fill):
    properties = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    properties.append(shading)


def _set_repeat_table_header(row):
    properties = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    properties.append(repeat)


def _add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instruction, end])


def _format_document(document):
    section = document.sections[0]
    # Assignment format: 1-inch margins and 1.5 line spacing for body text.
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(.28)
    section.footer_distance = Inches(.28)

    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(3)
    normal.paragraph_format.line_spacing = 1.5
    for name, size, color in [
        ("Heading 1", 13, "174A6E"),
        ("Heading 2", 11, "1D6585"),
    ]:
        style = document.styles[name]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(8)
        style.paragraph_format.space_after = Pt(2)
        style.paragraph_format.line_spacing = 1.0

    header = section.header.paragraphs[0]
    header.text = "PJM CAPACITY POLICY  |  PROJECT REPORT"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    header.runs[0].font.name = "Arial"
    header.runs[0].font.size = Pt(8)
    footer = section.footer.paragraphs[0]
    _add_page_number(footer)
    footer.runs[0].font.name = "Arial"
    footer.runs[0].font.size = Pt(8)


def _body(document, text, *, italic=False, bold_prefix=None):
    paragraph = document.add_paragraph()
    if bold_prefix and text.startswith(bold_prefix):
        lead = paragraph.add_run(bold_prefix)
        lead.bold = True
        paragraph.add_run(text[len(bold_prefix):])
    else:
        run = paragraph.add_run(text)
        run.italic = italic
    return paragraph


def _bullet(document, text):
    paragraph = document.add_paragraph(style="List Bullet")
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.add_run(text)
    return paragraph


def _table(document, headers, rows, widths=None):
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Light Shading Accent 1"
    table.autofit = True
    header = table.rows[0]
    _set_repeat_table_header(header)
    for index, value in enumerate(headers):
        cell = header.cells[index]
        cell.text = str(value)
        _set_cell_shading(cell, "174A6E")
        for run in cell.paragraphs[0].runs:
            run.font.name = "Arial"
            run.font.size = Pt(8)
            run.font.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)
    for values in rows:
        cells = table.add_row().cells
        for index, value in enumerate(values):
            cells[index].text = str(value)
            for paragraph in cells[index].paragraphs:
                paragraph.paragraph_format.space_after = Pt(1)
                paragraph.paragraph_format.line_spacing = 1
                for run in paragraph.runs:
                    run.font.name = "Arial"
                    run.font.size = Pt(7.7)
    if widths:
        for row in table.rows:
            for index, width in enumerate(widths):
                row.cells[index].width = Inches(width)
    document.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def _heading(document, number, title):
    document.add_heading(f"{number}. {title}", level=1)


def _next_page(document):
    document.add_page_break()


def _figure(document, image, caption, width=6.7):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(image), width=Inches(width))
    label = document.add_paragraph(caption)
    label.alignment = WD_ALIGN_PARAGRAPH.CENTER
    label.paragraph_format.space_after = Pt(4)
    for run in label.runs:
        run.italic = True
        run.font.size = Pt(8)


def _figure_pair(document, left, right, caption):
    """Two figures side by side in a borderless table (saves page space)."""
    table = document.add_table(rows=1, cols=2)
    for cell, image in zip(table.rows[0].cells, [left, right]):
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.line_spacing = 1
        paragraph.add_run().add_picture(str(image), width=Inches(3.15))
    label = document.add_paragraph(caption)
    label.alignment = WD_ALIGN_PARAGRAPH.CENTER
    label.paragraph_format.line_spacing = 1
    for run in label.runs:
        run.italic = True
        run.font.size = Pt(8.5)


NAMES = {
    "baseline": "Baseline",
    "higher_reserve": "Higher reserve (m=0.25)",
    "higher_renewable_floor": "Higher renewable floor ($4B/yr)",
    "avoid_extra_nuclear_retirement": "Avoid extra nuclear retirement",
    "clean_subsidy": "30% clean-energy subsidy",
    "scc_charge": "SCC charge $190/t (fossil only)",
}


def build_report():
    import json
    policy_dir = STUDY / "policy_scenarios"
    required = [STUDY / "optimization_status.json", STUDY / "monte_carlo_summary.json",
                STUDY / "surrogate_summary.json", SCENARIOS, policy_dir / "scc_sensitivity.csv"]
    missing = [path for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("Run the design studies and scenarios first: "
                                + ", ".join(str(path) for path in missing))
    optimizer = json.loads((STUDY / "optimization_status.json").read_text())
    monte_carlo = json.loads((STUDY / "monte_carlo_summary.json").read_text())
    surrogate = json.loads((STUDY / "surrogate_summary.json").read_text())
    policy = pd.read_csv(SCENARIOS).set_index("scenario").loc[list(NAMES)].reset_index()
    scc_sens = pd.read_csv(policy_dir / "scc_sensitivity.csv")
    importance = pd.read_csv(STUDY / "surrogate_importance.csv")
    cases = {k: pd.read_csv(STUDY / f"case_{k}_runs.csv") for k in "abc"}
    fail = {r["case"]: r for r in monte_carlo["failure_probability"]}
    base = policy.iloc[0]
    sub = policy.set_index("scenario").loc["clean_subsidy"]
    scc = policy.set_index("scenario").loc["scc_charge"]
    nuc = policy.set_index("scenario").loc["avoid_extra_nuclear_retirement"]
    flr = policy.set_index("scenario").loc["higher_renewable_floor"]
    pct = lambda row: (row.cumulative_CO2_Mt / base.cumulative_CO2_Mt - 1) * 100
    v = optimizer["v_opt"]

    document = Document()
    _format_document(document)
    document.core_properties.title = (
        "Tracing the Feedbacks: A Dynamical Systems Model of PJM Capacity Policy")

    # ---- Cover: item 1 (title) and Duke Community Standard ----
    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_before = Pt(60)
    run = title.add_run("Tracing the Feedbacks")
    run.bold = True
    run.font.size = Pt(24)
    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("Capacity Policy, Clean-Energy Subsidies and a Carbon Charge in a "
                     "Seven-State Dynamic Model of the PJM Grid").font.size = Pt(14)
    for text in ["Systems Modeling for Climate Response — Project Report",
                 "Department of Civil and Environmental Engineering, Duke University, Fall 2026", ""]:
        document.add_paragraph(text).alignment = WD_ALIGN_PARAGRAPH.CENTER
    statement = document.add_paragraph(
        "Duke Community Standard: “I have adhered to the Duke Community Standard in "
        "completing this assignment.”")
    statement.alignment = WD_ALIGN_PARAGRAPH.CENTER
    statement.paragraph_format.space_before = Pt(30)
    for text in ["Signature: ______________________________    Date: ______________",
                 "Print Name: ______________________________"]:
        document.add_paragraph(text).alignment = WD_ALIGN_PARAGRAPH.CENTER
    _next_page(document)

    # ---- 2. Overview + diagram ----
    _heading(document, 1, "Design challenge and system overview")
    _body(document,
          "PJM is the largest U.S. power market, serving about 95 GW of average load (2024) "
          "with a fleet that is still mostly fossil [1]. Its operator and the states in "
          "its footprint choose capacity-market rules, clean-energy support and carbon "
          "prices, and these choices interact through money and time: a reserve "
          "requirement raises capacity prices, prices steer investment, investment changes "
          "the fleet, and the fleet sets emissions for decades. The design challenge is to "
          "choose policy levers that minimize 30-year operational CO₂ while the grid still "
          "serves load and covers its peak. This matters because power-sector emissions "
          "depend on capital stock that is built or retired slowly, so early policy choices "
          "lock in outcomes. Capacity markets exist to close this adequacy–investment loop "
          "[3]. The model is a reduced, illustrative stock-and-flow system "
          "anchored to 2024 PJM load and capacity [1]; it is not a PJM forecast. "
          "Figure 1 shows the system and the analysis workflow.")
    workflow = ROOT / "outputs" / "workflow" / "pjm_workflow.png"
    _figure(document, workflow,
            "Figure 1. System and workflow: data and constants c, policy v and inputs u(t) "
            "drive the seven-state ODE; analysis(v,c) returns f and g to the scenario study, "
            "optimizer, Monte Carlo and surrogate.", width=5.0)

    # ---- 3. Five lists ----
    _heading(document, 2, "Model lists")
    document.add_heading("(a) State variables x (n = 7)", level=2)
    for text in [
        "X_N, X_R, X_F, X_S [MW]: operating nuclear, renewable, fossil and storage capacity. "
        "Each grows with investment and shrinks with retirement; investment depends on all "
        "four capacities, K and P_cap through the revenue scores and budget.",
        "E [Mt CO₂]: cumulative direct operational CO₂ since 2026. Depends on X_N, X_R, X_F "
        "through dispatch (fossil serves residual demand).",
        "K [$]: available investment capital. Increases with gross revenue (depends on all X "
        "and P_cap) and decreases with spending (depends on K).",
        "P_cap [$/MW-yr]: smoothed capacity-price signal. Relaxes toward a target set by "
        "credited capacity (all four X) relative to the required reserve.",
    ]:
        _bullet(document, text)
    document.add_heading("(b) Design variables v (three policy levers)", level=2)
    _body(document,
          "m is the planning reserve margin used in the capacity-price target. I_R,min is an "
          "annual renewable funding floor that is funded first from K (an allocation "
          "priority, not outside money). q_N scales a hypothetical 3,000 MW/yr extra nuclear "
          "retirement pulse in 2036–2041 (q_N = 0 retains those plants). Together they "
          "specify a procurement rule, an earmarking rule and a retention policy.")
    _table(document, ["Variable", "Symbol", "Lower", "Upper", "Units"], [
        ("Reserve margin target", "m", "0.05", "0.30", "fraction"),
        ("Renewable funding floor", "I_R,min", "0", "6×10⁹", "$/yr"),
        ("Extra nuclear-retirement multiplier", "q_N", "0", "2", "—"),
    ])
    document.add_heading("(c) System constants c", level=2)
    _body(document,
          "All costs are in unspecified constant model dollars (2020$ for the SCC). Values "
          "marked “model assumption” come from the original draft and are illustrative; "
          "sources are in docs/variable_dictionary.csv.")
    _table(document, ["Constant", "Symbol", "Value", "Units", "Basis"], [
        ("Initial capacity N/R/F/S", "X(0)", "33,453 / 27,015 / 131,812 / 5,167", "MW", "2024 PJM [1]"),
        ("Average load; peak/average", "D₀; D_pk/D₀", "94,787; 1.625", "MW; —", "2024 PJM [1]"),
        ("Load growth", "γ_D", "0.015 × r_growth", "1/yr", "model assumption"),
        ("Capital cost N/R/F/S", "c_j", "9.0 / 1.2 / 1.0 / 2.0", "$M/MW", "model assumption"),
        ("Retirement rate N/R/F/S", "δ_j", "1/60, 1/25, 1/35, 1/12", "1/yr", "model assumption"),
        ("Availability N; fossil max", "a_N; a_F", "0.92; 0.88", "—", "model assumption"),
        ("Renewable credit, half-sat.", "κ_R0; X_half", "0.55; 40,000", "—; MW", "mechanism [4],[5]"),
        ("Storage credit (4-h)", "κ_S", "0.85", "—", "duration from [4]"),
        ("Price cap, steepness, lag", "P_max; σ; τ_P", "100,000; 4; 2", "$/MW-yr; —; yr", "model assumption"),
        ("Deployable capital rate", "g", "0.20", "1/yr", "model assumption"),
        ("Per-technology investment cap", "I_cap", "1×10¹⁰", "$/yr", "model assumption"),
        ("Energy price proxy", "P_e", "7 × gas + 5", "$/MWh", "PJM heat rate ≈7.1 [7]"),
        ("Gas mean, reversion, vol.", "—", "3.5; 1.2; 1.0", "$/MMBtu; 1/yr; —", "model assumption, EIA [8]"),
        ("Nuclear emissions factor", "e_N", "0", "t/MWh", "operational only"),
        ("Clean subsidy (scenario)", "s_N, s_R, s_S", "0 (0.30 in scenario)", "—", "§45Y/48E base rate [13]"),
        ("Social cost of carbon (scenario)", "SCC", "0 ($190 in scenario)", "$/t CO₂ (2020$)", "EPA 2023 [10]"),
        ("Gas-level multiplier", "r_gas", "lognormal, median 1, CV 0.10", "—", "uncertain"),
        ("Load-growth multiplier", "r_growth", "lognormal, median 1, CV 0.10", "—", "uncertain"),
        ("Fossil emissions factor", "e_F", "triangular (0.37, 0.44, 0.59)", "t CO₂/MWh", "uncertain [2],[9]"),
    ])
    _body(document, "Justification of the uncertain constants:")
    for text in [
        "r_gas (lognormal, median 1, CV 0.10): gas prices are positive and right-skewed. "
        "Month-to-month variation is already in the seeded gas path; r_gas represents "
        "uncertainty in the 30-year average level. CV 0.10 is an engineering assumption. "
        "It is narrower than the EIA 2021–2025 monthly log-residual SD of 0.39 [8], "
        "because that SD measures monthly, not long-run, variation.",
        "r_growth (lognormal, median 1, CV 0.10): scales the 1.5%/yr load-growth rate "
        "(±1σ ≈ 1.35–1.65%/yr). Positive and skewed. The CV is an engineering "
        "assumption; data-center demand could push growth higher than this range.",
        "e_F (triangular 0.37 / 0.44 / 0.59 t CO₂/MWh): the low value is a combined-cycle "
        "gas unit at the model's 7 MMBtu/MWh heat rate (EIA 53.07 kg CO₂/MMBtu); the mode is "
        "the 2023 U.S. gas-generation average of 0.96 lb/kWh [9]; the high value is "
        "PJM's 2024 fossil mix, 14.5% coal and 44.5% gas generation [2], weighted "
        "by EIA coal (2.31 lb/kWh) and gas rates. Bounded by physics, so triangular.",
    ]:
        _bullet(document, text)
    _body(document,
          "Correlation: the three are sampled independently, but they are probably not "
          "independent. High gas prices favor coal over gas in dispatch, raising e_F (positive "
          "r_gas–e_F correlation). Fast load growth keeps older, coal-heavy units running "
          "(positive r_growth–e_F correlation). Gas price and load growth could be weakly "
          "negatively correlated through price-driven demand response. Ignoring the positive "
          "correlations makes the upper tail of f too thin. Failure analysis: fix v at "
          "the optimum, sample c (Monte Carlo case b), and count runs with any g > 0. Report "
          "this frequency with a Wilson interval. If no runs fail, use the ECDF of the "
          "most-binding constraint to estimate how far the system is from failure. Then "
          "stress that input, or use importance sampling in the tails.")
    document.add_heading("(d) Objective f", level=2)
    cq = cases["a"].f_CO2_Mt.quantile([.05, .95])
    _body(document,
          "f(v;c) = E(30 yr), cumulative operational CO₂ in Mt. Physically f lies between 0 "
          "(no fossil generation) and about 14,000 Mt (all of the ≈31,000 TWh of 30-year load "
          "served by fossil at 0.44 t/MWh). In this model it ranges from about "
          f"{cq.iloc[0]:,.0f} to {cq.iloc[1]:,.0f} Mt (5th–95th percentile, MCS case a).")
    document.add_heading("(e) Constraints g ≤ 0", level=2)
    for text in [
        "g₁ unmet energy: the generation fleet must serve all modeled load at every month.",
        "g₂ peak adequacy: credited capacity must cover projected peak load (the reserve "
        "target m itself is a price signal, not a hard constraint).",
        "g₃ budget: total investment cannot exceed the deployable budget gK.",
    ]:
        _bullet(document, text)

    # ---- 4. ODEs ----
    _heading(document, 3, "State equations")
    _body(document,
          "Intermediate variables: delivered generation G_N = a_N X_N, G_R = a_R(t) X_R, "
          "G_F = min(max(D − G_N − G_R, 0), a_F X_F), with curtailment taken from renewables "
          "first. Credited capacity is A = X_N + X_F + κ_R X_R + κ_S X_S, with "
          "κ_R = κ_R0 X_half/(X_half + X_R). Revenue is R_j = P_cap κ_j X_j + H P_e,j G_j, "
          "where P_e,F = max(P_e − SCC·e_F, 0). Investment I_j comes from allocating the "
          "budget gK: floors first, then by score R_j/(c_j(1−s_j)X_j), capped at I_cap.")
    _table(document, ["ODE", "Meaning"], [
        ("dX_N/dt = I_N/(c_N(1−s_N)) − δ_N X_N − min(q_N r(t), X_N/τ_ret)",
         "Nuclear builds minus age retirement minus the extra retirement pulse (tapered at zero stock)."),
        ("dX_R/dt = I_R/(c_R(1−s_R)) − δ_R X_R", "Renewable additions (subsidy lowers private cost) minus retirement."),
        ("dX_F/dt = I_F/c_F − δ_F X_F", "Fossil additions (no subsidy) minus retirement."),
        ("dX_S/dt = I_S/(c_S(1−s_S)) − δ_S X_S", "Storage additions minus retirement; storage only adds credited capacity."),
        ("dE/dt = H (e_N G_N + e_F G_F)/10⁶", "Operational CO₂ rate in Mt/yr; H = 8,760 h/yr."),
        ("dK/dt = Σ R_j − Σ I_j", "Gross revenue in, private investment out (subsidy is outside K)."),
        ("dP_cap/dt = (P_max σ(σ_k (Q − A)/Q) − P_cap)/τ_P, Q = (1+m) D_pk",
         "Price relaxes toward a sigmoid target that rises when credited capacity falls short of the requirement."),
    ], widths=[3.4, 3.1])

    # ---- 5. Objective and constraint analysis ----
    _heading(document, 4, "Objective and constraint analysis")
    _body(document,
          "The analysis is a mass balance on carbon and energy. f is the integral of the "
          "emissions rate, f = ∫₀³⁰ H e_F G_F(t) dt /10⁶. Since e_N = 0, only residual fossil "
          "generation matters, so any lever that adds clean energy (G_N + G_R) lowers f. Energy "
          "conservation, ΣG + U = D + C, defines unmet load U and curtailment C. Each "
          "constraint is written in dimensionless form:")
    _table(document, ["Constraint", "Dimensionless form", "Explanation"], [
        ("g₁ unmet energy", "max_t U(t) / D₀ ≤ 0",
         "U ≥ 0, so g₁ ≤ 0 only if load is always served; normalized by 2024 average load."),
        ("g₂ peak adequacy", "max_t [1 − A(t)/D_pk(t)] ≤ 0",
         "A ≥ D_pk written as 1 − A/D_pk ≤ 0; negative values give the spare margin."),
        ("g₃ budget", "max_t [Σ I_j(t) − gK(t)] / I_cap ≤ 0",
         "Spending cannot exceed the deployable budget; normalized by the $10B/yr cap."),
    ], widths=[1.3, 2.3, 2.9])
    _body(document,
          "analysis(v,c) simulates the ODE, takes f = E(30) and evaluates g from the "
          "monthly outputs. It also logs the row [v, r, f, g].")

    # ---- 6. Assumptions ----
    _heading(document, 5, "Assumptions")
    for text in [
        "Fossil plants serve residual demand rather than being dispatched by price. This is "
        "reasonable for a screening model where nuclear and renewables run first, and it "
        "avoids unit commitment. As a result, prices act on investment, not on dispatch.",
        "One pooled capital stock K collects all gross revenue (no fuel or O&M cost) and funds "
        "all technologies. This is helpful for a compact feedback loop but optimistic about "
        "capital, and it ties every technology's growth to total revenue.",
        "Paired comparisons use one seeded set of monthly demand, renewable and gas paths, "
        "so differences come from policy, not from noise.",
        "Clean subsidy: a constant 30% capital subsidy (the §45Y/§48E base rate [13]) "
        "for nuclear, renewables and storage, paid with public money outside K and with no "
        "budget limit. A production credit is treated as an equivalent capital subsidy. "
        "Current law ends most new wind and solar credits after 2027 and phases storage "
        "and nuclear down after 2033 [13], so the constant rate is an upper bound on "
        "current-law support.",
        "SCC: a $190/t (2020$) charge on fossil energy revenue only [10]. The charge is "
        "not recycled and does not raise the price other generators receive. Revenue is "
        "floored at zero. Model dollars are unspecified constant dollars and are not "
        "inflation-adjusted to 2020$.",
    ]:
        _bullet(document, text)

    # ---- 7. Coding ----
    _heading(document, 6, "Coding: mapping to fair_lite_demo.py")
    _body(document,
          "The code keeps the structure of the instructor's fair_lite_demo.py framework "
          "[17] and the multivarious package [16]. The 28 #* edit markers are inventoried "
          "one by one in docs/template_changes.md.")
    _table(document, ["fair_lite_demo.py / climate_constants.py", "This project"], [
        ("class c; _N, _M, _L; v_init, v_lb, v_ub", "grid_constants.py: class c (_N=3, _M=3, _L=3), bounds, SCENARIOS"),
        ("exogenous_inputs(time, c)", "grid_emissions_model.exogenous_inputs + grid_data.generate_paths (seeded monthly paths)"),
        ("system(t, x, u, c) via ode4u", "grid_emissions_model.system: 7 states, 21 outputs, ode4u RK4"),
        ("analysis(v, c) → f, g", "grid_emissions_model.analysis: f = E(30), g (3), logs v, r, f, g"),
        ("design_variable_study, plot_my_designs", "same names (grid_emissions_model, grid_demo.py)"),
        ("run_my_design_optimization (nms)", "grid_design_studies.optimize_design (nms, normalized v)"),
        ("mcs(v_medn, v_covn, N)", "grid_design_studies.run_monte_carlo: cases a, b, c"),
        ("— (mimo_srs exercise)", "grid_design_studies.fit_multivariate_surrogate"),
        ("__main__ block", "grid_demo.py modes: scenarios, optimize, design-studies"),
    ], widths=[2.6, 3.9])

    # ---- 8. Scenario study ----
    _heading(document, 7, "Design-variable (scenario) study")
    _body(document,
          "Six paired runs change one item from the baseline v_init: the three levers, "
          "plus two outside policies that are scenario constants rather than design "
          "variables. The first is a 30% capital subsidy for clean capacity, the base rate of "
          "the §45Y/§48E credits kept for storage and nuclear by P.L. 119-21 [13]. The "
          "second is a social cost of carbon (SCC) charged on fossil energy. I use EPA's "
          "2023 central estimate, $190/t CO₂ in 2020$ at a 2% near-term discount rate [10]. "
          "It is the most recent peer-reviewed federal value, and New York still applies it "
          "[18]. Federal use was withdrawn in 2025 [12], and the older IWG interim value is "
          "$51/t at 3% [11]. PJM generators in RGGI states (Delaware, Maryland, New Jersey, "
          "and Virginia again from July 2026) actually paid about $24/t in 2025 [14]. These "
          "two values are run as sensitivities. Model costs are in unspecified constant "
          "dollars; I treat them as 2020$ without inflation adjustment.")
    rows = []
    for _, row in policy.iterrows():
        per_t = (f"${row.subsidy_per_t_avoided:,.0f}" if pd.notna(row.subsidy_per_t_avoided) else "—")
        rows.append((NAMES[row.scenario], f"{row.cumulative_CO2_Mt:,.0f}", f"{pct(row):+.1f}%",
                     f"{row.unmet_MWh/1e6:.2f}", f"{row.min_adequacy_margin*100:+.1f}%",
                     f"{row.subsidy_outlay_dollars/1e9:,.0f}", per_t,
                     f"{row.damages_at_SCC_dollars/1e12:.2f}"))
    _table(document, ["Scenario", "CO₂ [Mt]", "vs base", "Unmet [TWh]", "Min margin",
                      "Subsidy [$B]", "$/t avoided", "Damages [$T]"], rows,
           widths=[1.8, .65, .6, .6, .65, .65, .7, .7])
    _body(document,
          "Damages = $190/t × cumulative CO₂ (constant 2020$, undiscounted). The subsidy "
          "column is 30-year public outlay. The floor is not counted as public money "
          "because it reallocates K. SCC sensitivity with the same "
          "charge: " + "; ".join(
              f"${r.scc:g}/t → {(r.cumulative_CO2_Mt/base.cumulative_CO2_Mt-1)*100:+.1f}% CO₂, "
              f"min margin {r.min_adequacy_margin*100:+.1f}%" for _, r in scc_sens.iterrows()) + ".")
    _figure_pair(document, policy_dir / "scenarios" / "cumulative_emissions.png",
                 policy_dir / "scenarios" / "adequacy.png",
                 "Figure 2. Scenario study output: cumulative CO₂ (left) and credited-capacity "
                 "margin over peak (right); line style marks the scenario.")
    _body(document,
          f"The 30% subsidy gives the largest cut ({pct(sub):+.1f}%) because it makes every "
          "private dollar build 1/0.7 times more clean MW. Its public cost is "
          f"${sub.subsidy_outlay_dollars/1e9:,.0f}B, or ${sub.subsidy_per_t_avoided:,.0f}/t "
          "avoided, about the $190/t SCC. Avoiding the extra nuclear retirement is next "
          f"({pct(nuc):+.1f}%), because each retained MW displaces fossil energy at 92% "
          f"availability. The renewable floor ({pct(flr):+.1f}%) and a higher reserve margin "
          "do little, because they only move money inside K. The fossil-only SCC charge "
          f"raises CO₂ ({pct(scc):+.1f}%) and breaks the adequacy screen. At $190/t the charge "
          "($84/MWh) exceeds the ~$30/MWh energy price, so fossil revenue drops to zero. "
          "Fossil output does not change, because dispatch is not price-based. And because K "
          "is pooled, there is less capital for every technology. This makes sense given the "
          "model structure, but it does not describe real carbon pricing. It shows that a "
          "carbon-price study needs price-based dispatch and revenue pass-through, and it "
          "steered the optimization toward the three levers that behave as expected.")

    # ---- 9. Optimization ----
    _heading(document, 8, "Design optimization")
    _table(document, ["Design variable", "Initial", "Lower", "Optimum", "Upper"], [
        ("m", "0.15", "0.05", f"{v[0]:.2f}", "0.30"),
        ("I_R,min [$B/yr]", "2.0", "0", f"{v[1]/1e9:.1f}", "6.0"),
        ("q_N", "1.0", "0", f"{v[2]:.2f}", "2.0"),
    ])
    g = optimizer["g"]
    _body(document,
          "The optimization uses nominal (non-random) constants on the seed-42 path, so "
          "that the result does not depend on random noise. Bounded Nelder–Mead (nms) "
          f"{optimizer['status'].replace('_', ' ')} after {optimizer['iterations']} iterations "
          f"and {optimizer['function_evaluations']} evaluations: f = "
          f"{optimizer['f_CO2_Mt']:,.1f} Mt, g = [{g[0]:.3g}, {g[1]:.4f}, {g[2]:.2g}]. The "
          "optimum is feasible (all g ≤ 0), with an adequacy margin of "
          f"{-g[1]*100:.1f}% over peak. It does not meet its own 30% reserve target. Every "
          "variable sits on a bound. I kept the bounds. f falls steadily as m and the "
          "floor rise, because the objective has no cost term, so any upper bound "
          "would bind. A test run with the floor widened to $10B/yr (the investment cap) "
          "lowered CO₂ by only ~1%. m = 0.30 is already above PJM's 20% target for 2027/28 "
          "[15], and q_N = 0 (no extra retirement) is a physical lower limit.")
    _figure_pair(document, STUDY / "optimization_objective_convergence.png",
                 STUDY / "optimization_constraint_convergence.png",
                 "Figure 3. Nelder–Mead convergence: best objective (left) and largest "
                 "normalized constraint (right).")

    # ---- 10. Monte Carlo ----
    _heading(document, 9, "Monte Carlo simulation")
    mc_rows = []
    labels = {"a": "(a) random v, random c", "b": "(b) fixed v*, random c",
              "c": "(c) random v, fixed c"}
    for k in "abc":
        q = cases[k].f_CO2_Mt.quantile([.05, .5, .95])
        mc_rows.append((labels[k], f"{fail[k]['failures']}/{fail[k]['runs']}",
                        f"{fail[k]['ci95_low']*100:.1f}–{fail[k]['ci95_high']*100:.2f}%",
                        f"{q.iloc[0]:,.0f} / {q.iloc[1]:,.0f} / {q.iloc[2]:,.0f}",
                        f"{cases[k].g_adequacy.max():+.4f}"))
    _table(document, ["Case", "Failures", "Wilson 95%", "CO₂ P5/P50/P95 [Mt]", "max g₂"], mc_rows)
    b = cases["b"]
    _body(document,
          f"Each case has {monte_carlo['runs_per_case']:,} runs on common random paths. "
          "Case (a) shows the spread when both the policy as built and the world are "
          "uncertain; it trains the surrogate. Case (b) fixes the optimized design and "
          "samples gas, load growth and e_F, so it is the only meaningful failure "
          "probability for the design we would actually adopt. Case (c) shows how sensitive "
          "the result is to small deviations from the chosen policy. "
          f"Case (b) gave {fail['b']['failures']} failures in {fail['b']['runs']:,} runs: "
          f"P_f = {fail['b']['failure_probability']:.1%}, Wilson 95% upper bound "
          f"{fail['b']['ci95_high']*100:.2f}%. The adequacy constraint comes closest to "
          f"binding: g₂ ranges from {b.g_adequacy.min():+.3f} to {b.g_adequacy.max():+.3f} "
          "(Figure 4), while unmet energy and budget stay at zero. In the model, failure "
          "would most likely come from faster load growth than the CV 0.10 range. The "
          "30% reserve target was missed in every run. If P_f were too high, the "
          "optimization could be repeated with a margin added to g₂ (for example, requiring "
          "A/D_pk ≥ 1.05), or with constraints evaluated at high-percentile load growth.")
    _figure_pair(document, STUDY / "ecdf_f_CO2_Mt.png", STUDY / "ecdf_g_adequacy.png",
                 "Figure 4. ECDFs for the three cases: objective (left) and adequacy "
                 "constraint (right); g₂ < 0 is feasible.")

    # ---- 11. Sensitivity ----
    _heading(document, 10, "Multivariate sensitivity analysis")
    corr = surrogate["heldout_correlations"]
    _body(document,
          "A second-order Hermite polynomial with an L1 penalty (mimo_srs [16]) was fit to "
          "case (a): six inputs (m, I_R,min, q_N, r_gas, r_growth, e_F), 70/30 train/test "
          "split. g₁ and g₃ were constant and were dropped. The penalty search covered "
          f"10⁻³–10⁶. The selected penalty {surrogate['selected_penalty']:.3g} gave held-out "
          "correlations " + ", ".join(f"{k} = {c_:.3f}" for k, c_ in corr.items()) +
          f" with {surrogate['sparse_fraction']:.0%} zero coefficients. Criteria met: "
          f"{'yes' if surrogate['criteria_passed'] else 'no'}.")
    if not surrogate["criteria_passed"]:
        _body(document,
              "The 80–97% correlation and >50% sparsity targets were not reached. "
              "The outputs are smooth, deterministic functions of six inputs, so "
              "even a few terms predict them almost perfectly. In addition, the pinned "
              "multivarious l1 solver adapts its penalty internally, so the penalty "
              "argument barely changes the fit (see surrogate_penalty_search.png). I "
              "report the measured values rather than tuning the model to pass.")
    tops = []
    for out, grp in importance.groupby("output", sort=False):
        top = grp.sort_values("grouped_abs_coefficient_including_interactions",
                              ascending=False).head(3)
        tops.append(f"{out}: " + ", ".join(top.input))
    _body(document,
          "Most influential inputs (sum of |scaled coefficients| of terms containing the "
          "input): " + "; ".join(tops) + ". For the objective, the uncertain constants "
          "(e_F, then load growth and gas level) matter more than any policy; among the "
          "policies, the nuclear-retention lever q_N matters most. Adequacy is driven by "
          "load growth (higher peak) and the gas level (higher energy revenue, so more "
          "capital). Among the policies, the renewable floor matters most for adequacy: it "
          "shifts money toward resources whose capacity credit declines with penetration. "
          "e_F barely affects adequacy.")
    _figure(document, STUDY / "testing_performance.png",
            "Figure 5. mimo_srs held-out predictions versus simulated outputs.", width=3.8)

    # ---- 12. Conclusions ----
    _heading(document, 11, "Conclusions and recommendations")
    for text in [
        f"Fund clean capacity with outside money. A 30% subsidy cut CO₂ {abs(pct(sub)):.0f}% "
        f"for about ${sub.subsidy_per_t_avoided:,.0f}/t avoided, close to the $190/t SCC. "
        "Earmarking existing capital (the renewable floor) did almost nothing, because it "
        "only reallocates the same money.",
        f"Retain existing nuclear. Avoiding 15 GW of extra retirement cut CO₂ "
        f"{abs(pct(nuc)):.0f}% with no outside money in this model. Real retention has a "
        "cost (support payments [6]) that the model does not price; that cost should be "
        "compared per tonne with the subsidy's.",
        "Do not rely on a reserve-margin increase for decarbonization. It raises capacity "
        "prices for all resources, including fossil, and changed CO₂ by under 1%.",
        "A carbon charge only works if it reaches the clean generators and the dispatch "
        "order. A fossil-only charge with no pass-through raised CO₂ in this model. Before "
        "recommending an SCC policy, the model needs price-based dispatch and a "
        "carbon-adjusted clearing price.",
        "The optimized combination (m = 0.30, $6B/yr floor, no extra retirement) passed the "
        "physical screens in all 1,000 case-(b) runs, but it relies on optimistic "
        "gross-revenue capital and should be read as a comparison between policies, not "
        "a forecast.",
    ]:
        _bullet(document, text)
    placeholder = _body(document,
          "[STUDENT TO WRITE — How my thinking changed over the semester, and what I found "
          "that motivated the change. See TODO_FOR_ME.md for prompts.]", italic=True)
    placeholder.runs[0].font.color.rgb = RGBColor(0xB0, 0x30, 0x30)

    # ---- 13. References ----
    document.add_heading("References", level=1)
    references = [
        "[1] Monitoring Analytics, LLC (2025). 2024 State of the Market Report for PJM, Vol. I Table 1 and Sec. 12 Table 12-1.",
        "[2] Monitoring Analytics, LLC (2025). 2024 Annual State of the Market Report for PJM (presentation), slides 18 and 21.",
        "[3] Cramton, P., Ockenfels, A., & Stoft, S. (2013). Capacity market fundamentals. Economics of Energy & Environmental Policy, 2(2).",
        "[4] Wang, J. et al. (2022). Crediting variable renewable energy and energy storage in capacity markets. IEEE Trans. Power Systems.",
        "[5] Bothwell, C., & Hobbs, B. F. (2017). Crediting wind and solar renewables in electricity capacity markets. The Electricity Journal.",
        "[6] Haratyk, G. (2017). Early nuclear retirements in deregulated U.S. markets. Energy Policy, 110, 150–166.",
        "[7] Zarnikau, J. et al. (2025). Price impacts of energy transition on the interconnected wholesale electricity markets in the Northeast United States. Energies, 18, 4019.",
        "[8] U.S. EIA. Henry Hub natural gas spot price (monthly) and Wholesale Electricity Market Data, 2025 workbook.",
        "[9] U.S. EIA. FAQ: How much carbon dioxide is produced per kilowatthour of U.S. electricity generation? (2023 data).",
        "[10] U.S. EPA (2023). Report on the Social Cost of Greenhouse Gases: Estimates Incorporating Recent Scientific Advances, Table ES.1.",
        "[11] Interagency Working Group on the Social Cost of Greenhouse Gases (2021). Technical Support Document: Interim Estimates under EO 13990.",
        "[12] Executive Order 14154, Unleashing American Energy (Jan. 20, 2025); OMB Memorandum M-25-27 (2025).",
        "[13] Cravath, Swaine & Moore LLP (July 7, 2025). “One Big Beautiful Bill” Enacted: Impact on Clean Energy Incentives (P.L. 119-21, §§45Y/48E).",
        "[14] RGGI, Inc. (2025). Auction results 67–70; Vermont Dept. of Public Service, RGGI Annual Report (Jan. 15, 2026).",
        "[15] PJM Interconnection (2025). 2027/2028 RPM Base Residual Auction Report.",
        "[16] Gavin, H. P. multivarious Python package (ode4u, nms, rvs, mimo_srs), github.com/hpgavin/multivarious, commit 6b4ab41.",
        "[17] Duke University CEE. Systems Modeling for Climate Response, Fall 2026: project assignment and fair_lite_demo.py.",
        "[18] New York State DEC (2025). Establishing a Value of Carbon: Guidelines for Use by State Agencies.",
    ]
    for reference in references:
        paragraph = document.add_paragraph(reference)
        paragraph.paragraph_format.left_indent = Inches(.25)
        paragraph.paragraph_format.first_line_indent = Inches(-.25)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_after = Pt(3)
    document.save(REPORT)

    if DESKTOP_COPY != REPORT:
        shutil.copy2(REPORT, DESKTOP_COPY)
    print(f"Saved editable report: {REPORT}")
    print(f"Updated desktop copy: {DESKTOP_COPY}")


if __name__ == "__main__":
    build_report()
