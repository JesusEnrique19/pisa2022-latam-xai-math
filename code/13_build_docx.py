"""Build manuscript.docx (from manuscript.md, with figures) and supplementary.docx (Tables S1-S6 from results/)."""
import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
MS, RES, FIG = ROOT / "manuscript", ROOT / "results", ROOT / "figures"
FIGS = sorted(FIG.glob("fig*.png"))


def base_doc():
    d = Document()
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.paragraph_format.line_spacing, st.paragraph_format.space_after = 1.5, Pt(6)
    for s in ("Heading 1", "Heading 2", "Heading 3", "Title"):
        d.styles[s].font.name = "Times New Roman"
        d.styles[s].element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    for sec in d.sections:
        sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2.5)
    return d


def add_line_numbers(d):
    for sec in d.sections:
        ln = OxmlElement("w:lnNumType")
        ln.set(qn("w:countBy"), "1"), ln.set(qn("w:restart"), "continuous")
        sec._sectPr.append(ln)


def runs(p, text):
    """Inline markdown: **bold**, *italic*, \\* escapes."""
    text = text.replace("\\*", "\x00").replace("\\|", "|")
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not tok:
            continue
        if tok.startswith("**"):
            r = p.add_run(tok[2:-2].replace("\x00", "*")); r.bold = True
        elif tok.startswith("*"):
            r = p.add_run(tok[1:-1].replace("\x00", "*")); r.italic = True
        else:
            p.add_run(tok.replace("\x00", "*"))


def shade(cell):
    tc = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), "E7E6E3"); tc.append(sh)


def table(d, rows, size=9):
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j); c.text = ""
            p = c.paragraphs[0]; p.paragraph_format.line_spacing = 1.0; p.paragraph_format.space_after = Pt(0)
            runs(p, str(v))
            for rr in p.runs:
                rr.font.size = Pt(size); rr.bold = rr.bold or i == 0
            if i == 0:
                shade(c)
    d.add_paragraph()


def build_manuscript():
    d = base_doc()
    lines = (MS / "manuscript.md").read_text(encoding="utf8").splitlines()
    i, in_captions = 0, False
    captions = []
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith("|"):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i]); i += 1
            rows = [[c.strip() for c in re.split(r"(?<!\\)\|", b.strip())[1:-1]] for b in block]
            table(d, [r for r in rows if not set("".join(r)) <= set("-: ")])
            continue
        if ln.startswith("# "):
            h = d.add_paragraph(); h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = h.add_run(ln[2:]); r.bold = True; r.font.size = Pt(15)
        elif ln.startswith("## "):
            in_captions = ln.startswith("## Figure captions")
            if not in_captions:
                d.add_heading(ln[3:], level=1)
        elif ln.startswith("### "):
            d.add_heading(ln[4:], level=2)
        elif ln.strip() == "---" or not ln.strip():
            pass
        elif in_captions:
            captions.append(ln)
        elif ln.startswith("- "):
            runs(d.add_paragraph(style="List Bullet"), ln[2:])
        elif re.match(r"^\d+\. ", ln):
            runs(d.add_paragraph(style="List Number"), re.sub(r"^\d+\. ", "", ln))
        else:
            runs(d.add_paragraph(), ln)
        i += 1
    d.add_page_break()
    d.add_heading("Figures", level=1)
    for img, cap in zip(FIGS, captions):
        d.add_picture(str(img), width=Cm(15.5))
        d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        runs(d.add_paragraph(), cap)
    add_line_numbers(d)
    d.save(MS / "manuscript.docx")
    print("manuscript.docx:", len(FIGS), "figures,", len(captions), "captions")


def fmt(df, nd=2):
    return [list(df.columns)] + [[f"{v:.{nd}f}" if isinstance(v, float) else v for v in r] for r in df.itertuples(index=False)]


def build_supplement():
    d = base_doc()
    h = d.add_paragraph(); r = h.add_run("Supplementary material"); r.bold = True; r.font.size = Pt(15)
    runs(d.add_paragraph(), "*Beyond socioeconomic status: an explainable machine-learning analysis of modifiable factors in "
         "mathematics achievement across 12 Latin American countries (PISA 2022)*")
    S = []
    t0 = pd.read_csv(RES / "table0_oecd_reproduction.csv")[["CNT", "math_est", "math_se", "math_oecd", "math_diff",
                                                             "read_est", "read_oecd", "scie_est", "scie_oecd"]]
    S.append(("Table S1. Reproduction of published OECD country means (ten plausible values, Fay-BRR standard errors).", t0, 1))
    a1 = pd.read_csv(RES / "tableA1_predictors.csv").rename(columns={"Unnamed: 0": "variable"})
    S.append(("Table S2. Predictors: OECD variable name, block, weighted mean, weighted SD and percentage missing (analytic sample).", a1, 2))
    lo = pd.read_csv(RES / "loco_by_pv.csv").groupby(["CNT", "model"])[["R2", "RMSE", "bias"]].mean().unstack("model")
    lo.columns = [f"{m} {k}" for k, m in lo.columns]
    S.append(("Table S3. Leave-one-country-out validation: weighted R², RMSE and mean bias (predicted − observed) in the held-out country, mean over ten plausible values.",
              lo.reset_index(), 3))
    t5 = pd.read_csv(RES / "table5_shap_importance.csv").rename(columns={"Unnamed: 0": "variable"})
    t5 = t5[["variable", "label", "block", "mean_abs_shap", "sd_across_pv", "top10_pv_count", "top10_seed_count",
             "top10_boot_share", "perm_importance_R2_drop", "rank_shap", "rank_perm", "robust_top10"]]
    S.append(("Table S4. Global SHAP importance of all 34 predictors (XGBoost), stability counts and permutation importance.", t5, 3))
    t2 = pd.read_csv(RES / "table2_linear_coefficients.csv")
    S.append(("Table S5. Linear baseline (M0): coefficients per SD of the predictor (score points), BRR × PV standard errors and t-values; country fixed effects and missingness indicators not shown.", t2, 2))
    t7 = pd.read_csv(RES / "table7_top_interactions.csv")
    S.append(("Table S6. Twenty strongest pairwise SHAP interactions (PV1 model, 2,000 students; mean absolute interaction in score points).", t7, 3))
    for cap, df, nd in S:
        runs(d.add_paragraph(), "**" + cap.split(".")[0] + ".**" + cap[len(cap.split(".")[0]) + 1:])
        table(d, fmt(df, nd), size=7.5)
    d.save(MS / "supplementary.docx")
    print("supplementary.docx:", len(S), "tables")


build_manuscript()
build_supplement()
