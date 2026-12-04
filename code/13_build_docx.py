"""Build the manuscript files from manuscript/manuscript.md (local only; the manuscript is not in the repository).

Outputs
- manuscript/manuscript.docx: full reading copy (authors and embedded figures).
- manuscript/lsae/: submission package for Large-scale Assessments in Education (double-anonymous review):
  manuscript_blinded.docx, title_page.docx, Figure1-6.png, Additional_file_1.docx (Tables S1-S6),
  Additional_file_2.docx (TRIPOD+AI checklist), cover_letter.docx (from cover_letter.md).
Journal rules applied: double spacing, line and page numbers, no page breaks, tables without shading,
figures uploaded as separate files with titles and legends in the manuscript.
"""
import re
import shutil
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
MS, RES, FIG = ROOT / "manuscript", ROOT / "results", ROOT / "figures"
OUT = MS / "lsae"
FIGS = sorted(FIG.glob("fig*.png"))
DOI = "https://doi.org/10.5281/zenodo.24763133"
BLINDED = "[withheld for double-anonymous review]"


def base_doc(spacing=2.0):
    d = Document()
    d.core_properties.author = ""
    d.core_properties.last_modified_by = ""
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.paragraph_format.line_spacing, st.paragraph_format.space_after = spacing, Pt(6)
    for s in ("Heading 1", "Heading 2", "Heading 3", "Title"):
        d.styles[s].font.name = "Times New Roman"
        d.styles[s].element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    for sec in d.sections:
        sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2.5)
        page_number(sec)
    return d


def page_number(sec):
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = text
        r._r.append(el)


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
    d.add_paragraph()


def render(d, lines):
    """Render markdown lines (headings, bullets, numbered lists, pipe tables, paragraphs) into d."""
    i = 0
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
            d.add_heading(ln[3:], level=1)
        elif ln.startswith("### "):
            d.add_heading(ln[4:], level=2)
        elif ln.strip() == "---" or not ln.strip() or ln.startswith("<!--"):
            pass
        elif ln.startswith("- "):
            runs(d.add_paragraph(style="List Bullet"), ln[2:])
        elif re.match(r"^\d+\. ", ln):
            runs(d.add_paragraph(style="List Number"), re.sub(r"^\d+\. ", "", ln))
        else:
            runs(d.add_paragraph(), ln)
        i += 1


def parts():
    t = (MS / "manuscript.md").read_text(encoding="utf8")
    head, body = t.split("\n---\n", 1)           # head = title + authors
    title = head.splitlines()[0]
    return t, head, title, body


def blind(body):
    body = re.sub(r"<!-- blind-start -->.*?<!-- blind-end -->",
                  "**Authors' contributions.** Provided on the separate title page to preserve double-anonymous review.", body, flags=re.S)
    return body.replace(DOI, BLINDED).replace("pisa2022-latam-xai-math", BLINDED)


def build_reading_copy():
    t, head, title, body = parts()
    d = base_doc(spacing=1.5)
    render(d, t.splitlines())
    d.add_heading("Figures", level=1)
    caps = [l for l in body.split("## Figure titles and legends")[1].split("## Additional files")[0].splitlines()
            if l.startswith("**Figure")]
    for img, cap in zip(FIGS, caps):
        d.add_picture(str(img), width=Cm(15.5))
        d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        runs(d.add_paragraph(), cap)
    add_line_numbers(d)
    d.save(MS / "manuscript.docx")


def build_blinded():
    t, head, title, body = parts()
    d = base_doc()
    render(d, [title, ""] + blind(body).splitlines())
    add_line_numbers(d)
    d.save(OUT / "manuscript_blinded.docx")
    txt = "\n".join(p.text for p in d.paragraphs)
    for name in ("Andrade Andrade", "JEAA", "pisa2022-latam", "Niama", "Llanga", "ESPOCH", "Riobamba", "zenodo.24763133", "@"):
        assert name not in txt, f"identifying string left in blinded manuscript: {name}"


def build_title_page():
    t, head, title, body = parts()
    decl = body.split("## Declarations")[1].split("\n---\n")[0].split("## References")[0]
    decl = re.sub(r"<!-- blind-(start|end) -->\n?", "", decl)
    d = base_doc()
    render(d, ["# Title page", ""] + head.splitlines() + [
        "", "**Article type:** Research article", "", "## Declarations"] + decl.splitlines())
    d.save(OUT / "title_page.docx")


def fmt(df, nd=2):
    return [list(df.columns)] + [[f"{v:.{nd}f}" if isinstance(v, float) else v for v in r] for r in df.itertuples(index=False)]


def build_additional_file_1():
    _, _, title, _ = parts()
    d = base_doc(spacing=1.15)
    h = d.add_paragraph(); r = h.add_run("Additional file 1. Supplementary tables S1–S6"); r.bold = True; r.font.size = Pt(15)
    runs(d.add_paragraph(), "*" + title[2:] + "*")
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
    d.save(OUT / "Additional_file_1.docx")


def build_additional_file_2():
    d = base_doc(spacing=1.15)
    lines = (MS / "tripod_ai_checklist.md").read_text(encoding="utf8").splitlines()
    lines[0] = "# Additional file 2. " + lines[0][2:]
    render(d, lines)
    d.save(OUT / "Additional_file_2.docx")


def build_cover_letter():
    src = MS / "cover_letter.md"
    if src.exists():
        d = base_doc(spacing=1.15)
        render(d, src.read_text(encoding="utf8").splitlines())
        d.save(OUT / "cover_letter.docx")


OUT.mkdir(exist_ok=True)
build_reading_copy()
build_blinded()
build_title_page()
build_additional_file_1()
build_additional_file_2()
build_cover_letter()
for k, f in enumerate(FIGS, 1):
    shutil.copy(f, OUT / f"Figure{k}.png")
print("built:", sorted(p.name for p in OUT.iterdir()))
