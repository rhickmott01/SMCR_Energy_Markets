"""Build the editable project report from current design-study outputs."""
from pathlib import Path
import shutil
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    section.top_margin = Inches(.58)
    section.bottom_margin = Inches(.58)
    section.left_margin = Inches(.68)
    section.right_margin = Inches(.68)
    section.header_distance = Inches(.28)
    section.footer_distance = Inches(.28)

    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(9.4)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.02
    for name, size, color in [
        ("Heading 1", 16, "174A6E"),
        ("Heading 2", 11.5, "1D6585"),
    ]:
        style = document.styles[name]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(0)
        style.paragraph_format.space_after = Pt(6)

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


def _scenario_figure(frame, path):
    labels = {
        "baseline": "Baseline",
        "higher_reserve": "Higher reserve",
        "higher_renewable_floor": "Higher renewable floor",
        "avoid_extra_nuclear_retirement": "Avoid extra nuclear retirement",
    }
    data = frame.copy()
    fig, ax = plt.subplots(figsize=(7, 2.8))
    values = data["cumulative_CO2_Mt"] / 1000
    bars = ax.bar([labels.get(v, v) for v in data.scenario], values,
                  color=["#557A95", "#6C9A8B", "#65A38C", "#D08A4D"])
    ax.set_ylabel("30-year operational CO₂ (billion tonnes)")
    ax.set_title("Illustrative policy comparisons")
    ax.tick_params(axis="x", labelrotation=15, labelsize=8)
    ax.grid(axis="y", alpha=.2)
    ax.set_axisbelow(True)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x()+bar.get_width()/2, value+.06, f"{value:.2f}",
                ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def build_report():
    required = [
        STUDY / "optimization_status.json",
        STUDY / "monte_carlo_summary.json",
        STUDY / "surrogate_summary.json",
        SCENARIOS,
    ]
    missing = [path for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("Run the design studies and scenarios first: "
                                + ", ".join(str(path) for path in missing))

    import json
    optimizer = json.loads((STUDY / "optimization_status.json").read_text())
    monte_carlo = json.loads((STUDY / "monte_carlo_summary.json").read_text())
    surrogate = json.loads((STUDY / "surrogate_summary.json").read_text())
    policy = pd.read_csv(SCENARIOS)

    with tempfile.TemporaryDirectory(prefix="pjm-report-") as temp:
        figures = Path(temp)
        scenario_png = figures / "policy_scenarios.png"
        _scenario_figure(policy, scenario_png)
        document = Document()
        _format_document(document)
        document.core_properties.title = (
            "Tracing the Feedbacks: A Dynamical Systems Model of PJM Capacity Policy"
        )
        document.core_properties.subject = "Updated project report"

        # Cover
        title = document.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title.paragraph_format.space_before = Pt(90)
        run = title.add_run("Tracing the Feedbacks")
        run.bold = True
        run.font.name = "Arial"
        run.font.size = Pt(26)
        subtitle = document.add_paragraph()
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = subtitle.add_run(
            "A Dynamical Systems Model of PJM Capacity Policy and Generation Emissions"
        )
        run.font.size = Pt(16)
        for text in [
            "Updated Project Report",
            "Systems Modeling for Climate Response",
            "Department of Civil and Environmental Engineering",
            "Duke University | Fall 2026",
            "",
            "Prepared by: ______________________________",
            "Date: __________________",
        ]:
            paragraph = document.add_paragraph(text)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if text == "Updated Project Report":
                paragraph.runs[0].bold = True
                paragraph.runs[0].font.size = Pt(12)
        paragraph = document.add_paragraph(
            "This is an illustrative class project, not a PJM forecast. "
            "The main numerical inputs and limitations are stated directly in the report."
        )
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_before = Pt(22)
        _next_page(document)

        # 1
        _heading(document, 1, "Project overview")
        _body(document,
              "I use a simple monthly stock-and-flow model to ask how capacity policy "
              "and changing grid conditions affect direct operational emissions from "
              "generation in PJM. The model tracks nuclear, renewable, fossil, and "
              "storage capacity, investment capital, a capacity-price proxy, and "
              "cumulative CO₂. It links adequacy to the price proxy, investment "
              "allocation, the generation mix, and emissions.")
        _body(document,
              "The project is about applying a dynamical-systems approach, not "
              "reproducing PJM's full market. Initial load and technology-group "
              "capacity use 2024 PJM Monitor values as historical anchors; the "
              "simulation begins in hypothetical 2026. Other key values, including "
              "growth, costs, financial states, and operational accreditation, "
              "remain assumptions.")
        _body(document,
              f"The updated workflow includes a local policy optimization, three "
              f"paired Monte Carlo cases with {monte_carlo['runs_per_case']:,} runs "
              f"each, and a multivariate polynomial surrogate. The optimizer found "
              f"a feasible local design with cumulative operational emissions of "
              f"{optimizer['f_CO2_Mt']:,.1f} Mt under the model's peak-coverage "
              "screen. That screen does not enforce the chosen reserve target.")
        _body(document,
              "My main conclusion is that changing capacity policy changes the "
              "model's emissions path, but the result depends on the assumptions "
              "that connect revenue, investment, and capacity. The outputs are "
              "useful for comparing feedbacks within this model, not for estimating "
              "real-world PJM reliability or predicting future emissions.")
        _next_page(document)

        # 2
        _heading(document, 2, "System boundary and workflow")
        _body(document,
              "The boundary covers four technology groups and a simplified "
              "capacity-market signal. Demand, renewable availability, natural-gas "
              "prices, and a hypothetical nuclear-retirement pulse are inputs. "
              "There is no unit commitment, transmission network, bidding strategy, "
              "construction pipeline, or explicit storage dispatch.")
        workflow = ROOT / "outputs" / "workflow" / "pjm_workflow.png"
        if workflow.exists():
            _figure(document, workflow, "Figure 1. Project workflow and main model stages.")
        _body(document,
              "The main feedback is: lower credited capacity raises the target "
              "capacity-price proxy; higher revenue scores can direct more "
              "investment toward capacity; additional capacity can improve the "
              "modeled adequacy margin. Investment and price adjust over time, so "
              "the system response is delayed. Renewable capacity also changes "
              "generation and emissions, while its capacity credit declines as "
              "renewable penetration increases.")
        _body(document,
              "The model calculates delivered generation before revenues and "
              "operational emissions. It records both unmet load and curtailment "
              "so lower emissions caused by failing to serve load are not treated "
              "as a successful outcome.")
        _next_page(document)

        # 3
        _heading(document, 3, "Model lists: states and flows")
        _body(document,
              "I kept the instructor-style separation between state variables, "
              "exogenous inputs, design variables, uncertain values, and fixed "
              "model constants. The model has seven states:")
        _table(document, ["State", "Meaning", "Unit"],
               [
                   ("X_N, X_R, X_F, X_S", "Operating nuclear, renewable, fossil, storage capacity", "MW"),
                   ("E", "Cumulative direct operational CO₂ since model start", "Mt CO₂"),
                   ("K", "Available investment capital", "$"),
                   ("P_cap", "Smoothed capacity-price proxy", "$/MW-year"),
               ])
        _body(document,
              "Capacity states accumulate construction and retirements. E accumulates "
              "emissions. K changes with gross modeled revenues and investment. "
              "P_cap moves toward a target based on credited supply and required "
              "capacity. These definitions are deliberately compact; the model "
              "does not resolve individual generating units.")
        _body(document,
              "For generation, nuclear and fossil availability use fixed capacity "
              "factors. Renewable availability changes along a seeded synthetic "
              "path. Storage is counted only in the capacity proxy; it does not "
              "generate energy in this version.")
        _next_page(document)

        # 4
        _heading(document, 4, "Model lists: inputs, policies, and constants")
        _table(document, ["List", "Contents", "Treatment"],
               [
                   ("Exogenous inputs", "Average/peak demand, renewable availability, gas-linked energy-price proxy, nuclear-retirement pulse", "Seeded monthly paths and stated schedules"),
                   ("Design variables", "Reserve policy m; renewable funding floor; extra nuclear-retirement multiplier", "Bounded policy values searched by optimizer"),
                   ("Uncertain constants", "Gas level multiplier; load-growth multiplier; fossil emissions factor e_F", "Lognormal multipliers; provisional triangular e_F"),
                   ("Fixed constants", "Technology costs, retirement rates, capacity factors, storage credit, deployment rate, price response", "Illustrative unless directly tied to source"),
                   ("Model outputs", "Cumulative CO₂, unmet load, adequacy margin, budget use", "Compared for policy and uncertainty cases"),
               ])
        _body(document,
              "The policy bounds are m=[0.05, 0.30], renewable floor=[0, $6B/year], "
              "and retirement multiplier=[0, 2]. The optimized design reaches the "
              "upper bounds for m and the renewable floor, and the lower bound for "
              "the retirement multiplier. These are study bounds, not proposed "
              "market rules.")
        _body(document,
              "For uncertainty, gas and load-growth multipliers have median 1 and "
              "coefficient of variation 0.10. The fossil factor uses the approved "
              "provisional triangular range (0.36, 0.45, 0.54) t CO₂/MWh. This "
              "range is based on the earlier ±20% sensitivity range, not a measured "
              "PJM probability distribution.")
        _next_page(document)

        # 5
        _heading(document, 5, "Core equations and units")
        _body(document,
              "The equations keep the key physical checks visible. D is demand "
              "(MW), and delivered generation is measured in MW. Unmet load U and "
              "curtailment C satisfy the balance identity:")
        _table(document, ["Quantity", "Simplified equation", "Interpretation"],
               [
                   ("Generation", "G_N=a_N X_N; G_R=a_R X_R; G_F=min(remaining demand, a_F X_F)", "Delivered MW by technology"),
                   ("Power balance", "ΣG + U = D + C", "Unserved demand and spill remain explicit"),
                   ("Credited capacity", "A=X_N+κ_R X_R+X_F+κ_S X_S", "Simple capacity-credit proxy"),
                   ("Required capacity", "Q=(1+m)D_peak", "Policy reserve signal"),
                   ("Price proxy", "dP_cap/dt=(P_target−P_cap)/τ_P", "First-order adjustment toward a sigmoid target"),
                   ("Emissions", "dE/dt=8760(e_N G_N+e_F G_F)/10⁶", "Mt CO₂ per year"),
               ])
        _body(document,
              "The energy conversion uses 8,760 hours per year and emissions "
              "factors in tonnes per MWh. The model integrates the resulting "
              "emissions rate into E. Curtailment is applied before energy revenues "
              "and emissions are counted.")
        _body(document,
              "Investment minimums are funded first, subject to the available "
              "budget. Remaining funds are allocated using a gross-revenue score "
              "and technology-specific caps. The model does not subtract fuel, "
              "operating, debt, or construction costs from revenue; capital growth "
              "is therefore optimistic and uncalibrated.")
        _next_page(document)

        # 6
        _heading(document, 6, "Objective and feasibility screen")
        _body(document,
              "The optimization minimizes cumulative operational CO₂ at the end "
              "of the 30-year horizon: f(v;c)=E(30). The objective is reported in "
              "Mt CO₂. Emissions are not minimized in isolation: the design must "
              "also pass the following model screens.")
        _table(document, ["Constraint", "Pass condition", "Meaning"],
               [
                   ("Unmet energy", "max(U)/94,787 MW ≤ 1e-10", "No modeled unmet power"),
                   ("Adequacy", "−min(A/D_peak−1) ≤ 1e-10", "Credited capacity covers projected peak load"),
                   ("Budget", "max(investment−budget)/$10B/year ≤ 1e-10", "Investment stays within available deployment budget"),
               ])
        _body(document,
              "The adequacy screen deliberately does not require the policy reserve "
              "target m to be met. This allowed the emissions optimization to find "
              "a feasible point without claiming reserve-margin compliance. The "
              "selected design misses its own reserve target. Passing this screen "
              "does not establish PJM reliability, ELCC, or loss-of-load "
              "expectation compliance.")
        _body(document,
              "Feasibility is judged with a small numerical tolerance because "
              "investment and budget calculations can differ at floating-point "
              "precision. The screen is a transparent course-project check, not "
              "a regulatory standard.")
        _next_page(document)

        # 7
        _heading(document, 7, "Data and documented assumptions")
        _table(document, ["Input", "Historical anchor / assumption", "Status"],
               [
                   ("Average load", "94,787 MW; 2024 average hourly load plus exports", "PJM Monitor source"),
                   ("Peak load", "154,045 MW; 2024 peak load plus exports", "PJM Monitor source"),
                   ("Initial capacity", "Nuclear 33,452.6; renewable 27,014.8; fossil 131,812.3; storage 5,167.3 MW", "Derived technology sums"),
                   ("Unassigned capacity", "1,394.1 MW", "Kept outside modeled groups"),
                   ("Growth and costs", "Illustrative values; 1.5% annual demand growth", "Not calibrated to PJM"),
                   ("Energy-price proxy", "7 MMBtu/MWh × gas price + $5/MWh", "Not an LMP model"),
               ])
        _body(document,
              "The capacity values are derived from the 2024 PJM State of the "
              "Market report. The technology groupings are arithmetic sums of "
              "reported unit types. Table 12-1 includes energy-only and external "
              "units and uses summer capacity ratings; it is not directly "
              "interchangeable with every PJM installed-capacity total. The "
              "simulation start remains a hypothetical 2026 projection.")
        _body(document,
              "The public gas data used in the optional experiment are Henry Hub, "
              "not delivered PJM gas. A compact EIA electricity series is a "
              "published daily weighted index, not all-hours system LMP. Direct "
              "PJM API access was unavailable without credentials, so the main "
              "runs use seeded synthetic energy-price paths.")
        _body(document,
              "The source definitions and limitations are listed in the repository "
              "data-source note. Literature informs qualitative mechanisms; "
              "external study coefficients are not transplanted into this model.")
        _next_page(document)

        # 8
        _heading(document, 8, "Implementation and verification")
        _body(document,
              "The model is implemented in Python using the multivarious ODE "
              "solver. Comparisons use fixed path seeds so policy changes are not "
              "confounded with a new random weather or demand path. The design "
              "study writes per-run input/output CSVs, optimizer evaluations, "
              "JSON summaries, and figures under outputs/design_studies/.")
        _body(document,
              "The project test suite passed 16 tests. Tests cover dimensions and "
              "history logging, repeatability under fixed seeds, generation "
              "balance, nonnegative capacity stocks, emissions-factor edge cases, "
              "budget/floor allocation, retirement boundaries, price bounds, "
              "invalid inputs, and uncertainty outputs.")
        _body(document,
              "A separate artifact audit verified the three raw Monte Carlo "
              "tables, the optimizer result, the Wilson intervals, surrogate "
              "files, source hashes, and the editable workflow figure. The "
              "numerical step-size check showed close results at a half-month "
              "step, but non-smooth allocation and dispatch mean this is not a "
              "proof of formal fourth-order convergence.")
        _body(document,
              "The model is intentionally kept small. The numerical checks show "
              "that it runs consistently; they do not validate its assumptions "
              "against PJM operations.")
        _next_page(document)

        # 9
        _heading(document, 9, "Policy scenario comparison")
        rows = []
        order = ["baseline", "higher_reserve", "higher_renewable_floor",
                 "avoid_extra_nuclear_retirement"]
        names = {
            "baseline": "Baseline",
            "higher_reserve": "Higher reserve",
            "higher_renewable_floor": "Higher renewable floor",
            "avoid_extra_nuclear_retirement": "Avoid extra nuclear retirement",
        }
        policy = policy.set_index("scenario").loc[order].reset_index()
        baseline_co2 = float(policy.loc[0, "cumulative_CO2_Mt"])
        for _, row in policy.iterrows():
            rows.append((
                names[row.scenario],
                f"{row.cumulative_CO2_Mt:,.0f}",
                f"{(row.cumulative_CO2_Mt/baseline_co2-1)*100:+.1f}%",
                f"{row.unmet_MWh/1e6:.2f}",
                f"{row.min_adequacy_margin*100:.1f}%",
            ))
        _table(document,
               ["Policy case", "CO₂ [Mt]", "vs. baseline", "Unmet [TWh]", "Min. margin"],
               rows)
        _figure(document, scenario_png,
                "Figure 2. Cumulative operational emissions under four illustrative policies.",
                width=6.6)
        _body(document,
              "The comparison changes one policy lever at a time from the "
              "baseline. All four cases serve modeled demand under the screen. "
              "Avoiding the extra nuclear-retirement pulse produces the largest "
              "reduction in this model; raising the renewable funding floor also "
              "reduces emissions. These are conditional model comparisons, not "
              "causal forecasts. The capacity margin remains a model proxy.")
        _next_page(document)

        # 10
        _heading(document, 10, "Optimization")
        v = optimizer["v_opt"]
        _table(document, ["Policy variable", "Initial", "Optimized", "Bound range"],
               [
                   ("Reserve policy m", "0.15", f"{v[0]:.2f}", "0.05–0.30"),
                   ("Renewable floor [$B/year]", "2.0", f"{v[1]/1e9:.1f}", "0–6"),
                   ("Retirement multiplier", "1.0", f"{v[2]:.1f}", "0–2"),
               ])
        convergence = STUDY / "optimization_objective_convergence.png"
        if convergence.exists():
            _figure(document, convergence,
                    "Figure 3. Best objective over optimizer evaluations.", width=5.8)
        _body(document,
              f"The bounded Nelder–Mead search {optimizer['status'].replace('_', ' ')} "
              f"after {optimizer['iterations']} iterations and "
              f"{optimizer['function_evaluations']} objective evaluations. The "
              f"reported design has cumulative emissions of "
              f"{optimizer['f_CO2_Mt']:,.1f} Mt and zero unmet energy under the "
              f"nominal path. Its minimum adequacy margin is "
              f"{optimizer['metrics']['min_adequacy_margin']*100:.2f}%.")
        _body(document,
              "The optimum sits on the tested bounds and does not meet its 30% "
              "reserve target. Nelder–Mead is a local search, so convergence is "
              "not a guarantee of a global minimum. Results also depend on the "
              "nominal synthetic path, objective, bounds, and simplified "
              "investment rules.")
        _next_page(document)

        # 11
        _heading(document, 11, "Monte Carlo analysis")
        case_rows = []
        case_names = {
            "a": "Policies and constants vary",
            "b": "Constants vary; policy fixed",
            "c": "Policy varies; constants fixed",
        }
        for result in monte_carlo["failure_probability"]:
            runs = pd.read_csv(STUDY / f"case_{result['case']}_runs.csv")
            q = runs.f_CO2_Mt.quantile([.05, .5, .95])
            case_rows.append((
                f"{result['case']}: {case_names[result['case']]}",
                f"{result['failures']}/{result['runs']}",
                f"{result['ci95_low']*100:.1f}–{result['ci95_high']*100:.1f}%",
                f"{q.iloc[0]:,.0f} / {q.iloc[1]:,.0f} / {q.iloc[2]:,.0f}",
            ))
        _table(document,
               ["Case", "Failures", "Wilson 95% interval", "CO₂ P5 / P50 / P95 [Mt]"],
               case_rows)
        ecdf = STUDY / "ecdf_f_CO2_Mt.png"
        if ecdf.exists():
            _figure(document, ecdf,
                    "Figure 4. Emissions empirical distributions for the three paired cases.",
                    width=5.9)
        _body(document,
              "Each case contains 1,000 runs using common path innovations. Case "
              "(a) varies policy and uncertain constants; (b) varies the constants "
              "while holding policy at the optimum; (c) varies policy with "
              "constants fixed. All cases had zero violations of the model's "
              "unmet-load, adequacy, and budget screens. The selected reserve "
              "target was missed in every run.")
        _body(document,
              "The zero count is not evidence that real PJM has zero failure risk. "
              "It describes only these equations and assumed distributions; the "
              "upper Wilson bound for zero failures in 1,000 runs is about 0.38%.")
        _next_page(document)

        # 12
        _heading(document, 12, "Multivariate sensitivity")
        correlations = surrogate["heldout_correlations"]
        _table(document, ["Surrogate check", "Result"],
               [
                   ("Method", surrogate["method"]),
                   ("Inputs", ", ".join(surrogate["inputs"])),
                   ("Outputs", ", ".join(surrogate["outputs"])),
                   ("Held-out correlation", "; ".join(
                       f"{key}: {value:.3f}" for key, value in correlations.items())),
                   ("Small-coefficient fraction", f"{surrogate['sparse_fraction']*100:.1f}%"),
                   ("Reference criteria", "Not met" if not surrogate["criteria_passed"] else "Met"),
               ])
        performance = STUDY / "testing_performance.png"
        if performance.exists():
            _figure(document, performance,
                    "Figure 5. Held-out surrogate predictions against simulated outputs.",
                    width=5.8)
        _body(document,
              "A second-order Hermite MIMO polynomial with an L1 penalty was fit "
              "to case (a), using a fixed 70/30 train/test split. Structurally "
              "constant outputs were left out. Both held-out correlations are "
              "above the assignment's stated 0.80–0.97 range, while the "
              "coefficient zero fraction is below the 50% sparsity target.")
        _body(document,
              "I report this as a completed surrogate exercise whose reference "
              "criteria were not achieved, rather than tuning the model to make "
              "the check pass. Coefficient importance is a screening aid, not a "
              "causal ranking.")
        _next_page(document)

        # 13
        _heading(document, 13, "Conclusions and next steps")
        _body(document,
              "This project now runs the optimization, three uncertainty cases, "
              "and a multivariate surrogate within a simple dynamical model. "
              "The results show how a reserve-price signal, renewable funding "
              "priority, and a nuclear-retirement assumption can change the "
              "modeled emissions outcome. Reporting unmet energy, adequacy, and "
              "budget alongside emissions helps keep the comparison interpretable.")
        _body(document,
              "The most important caveat is that this is a class-project "
              "illustration. The initial conditions are anchored to 2024 source "
              "values, not calibrated for 2026; several inputs are assumed; the "
              "price and capacity mechanisms are proxies; and storage is not "
              "dispatched. Neither feasibility nor Monte Carlo failure frequency "
              "should be presented as PJM reliability certification.")
        _body(document, "The next steps I would prioritize are:")
        for text in [
            "Keep the assumptions table current and validate the hypothetical start year.",
            "Replace gross-revenue accumulation with a simple sourced cost treatment.",
            "Add construction delay and an hourly storage/adequacy check only if the project scope needs them.",
            "Use authorized PJM price data before making claims about market outcomes.",
        ]:
            _bullet(document, text)
        _body(document,
              "For the present assignment, I consider the implementation complete "
              "and the results reproducible. The clearest finding is about model "
              "feedbacks and assumptions, not a single policy recommendation.")
        _next_page(document)

        # References
        document.add_heading("References", level=1)
        references = [
            "[1] Monitoring Analytics, LLC. (2025). 2024 State of the Market Report for PJM, Volume I, Table 1 and Section 12, Table 12-1.",
            "[2] Cramton, P., Ockenfels, A., & Stoft, S. (2013). Capacity Market Fundamentals. Economics of Energy & Environmental Policy, 2(2).",
            "[3] Wang, J. et al. (2022). Crediting Variable Renewable Energy and Energy Storage in Capacity Markets. IEEE Transactions on Power Systems.",
            "[4] Bothwell, C., & Hobbs, B. F. (2017). Crediting Wind and Solar Renewables in Electricity Capacity Markets. The Electricity Journal.",
            "[5] Haratyk, G. (2017). Early nuclear retirements in deregulated U.S. markets. Energy Policy, 110, 150–166.",
            "[6] Zarnikau, J. et al. (2025). Price Impacts of Energy Transition on the Interconnected Wholesale Electricity Markets in the Northeast United States. Energy Strategy Reviews.",
            "[7] U.S. Energy Information Administration. Henry Hub Natural Gas Spot Price; Wholesale Electricity Market Data and 2025 workbook.",
            "[8] Monitoring Analytics, LLC. (2024). 2024 State of the Market Report for PJM, report landing page and supporting tables.",
            "[9] multivarious Python package. ODE solver, optimization, random-variable, and MIMO surrogate routines; installed interface documented in docs/dependency_api.md.",
            "[10] Duke University, Department of Civil and Environmental Engineering. Systems Modeling for Climate Response, Fall 2026 project materials supplied for this course.",
        ]
        for reference in references:
            paragraph = document.add_paragraph(reference)
            paragraph.paragraph_format.left_indent = Inches(.18)
            paragraph.paragraph_format.first_line_indent = Inches(-.18)
            paragraph.paragraph_format.space_after = Pt(5)
        _body(document,
              "Additional source definitions, supplied-paper notes, and model "
              "limitations are retained in docs/data_sources.md, "
              "docs/evidence_register.md, and docs/model_note.md.",
              italic=True)

        document.save(REPORT)

    if DESKTOP_COPY != REPORT:
        shutil.copy2(REPORT, DESKTOP_COPY)
    print(f"Saved editable report: {REPORT}")
    print(f"Updated desktop copy: {DESKTOP_COPY}")


if __name__ == "__main__":
    build_report()
