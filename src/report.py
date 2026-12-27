"""Fill the report template from outputs/ and render report + memo PDFs."""
import re, duckdb, os, pandas as pd, matplotlib
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, Image, Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT = Path(__file__).resolve().parents[1]; os.chdir(ROOT)

def pdf(md, path, size=9.5):
    fonts = Path(matplotlib.get_data_path()) / "fonts/ttf"
    pdfmetrics.registerFont(TTFont("D", fonts / "DejaVuSans.ttf")); pdfmetrics.registerFont(TTFont("DB", fonts / "DejaVuSans-Bold.ttf"))
    pdfmetrics.registerFontFamily("D", normal="D", bold="DB", italic="D", boldItalic="DB")
    s = getSampleStyleSheet()
    for n in ("Normal", "Title", "Heading2", "Heading3"):
        s[n].fontName = "D" if n == "Normal" else "DB"
    s["Normal"].fontSize, s["Normal"].leading, s["Normal"].spaceAfter = size, size * 1.4, 4
    s["Title"].fontSize = 15
    fmt = lambda t: re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t.replace("&", "&amp;").replace("<", "&lt;")).replace("`", "")
    W = A4[0] - 80; story, rows = [], []
    def flush():
        if rows:
            small = s["Normal"].clone("t", fontSize=7, leading=8.5, spaceAfter=0)
            n = len(rows[0]); widths = [W * .32] + [W * .68 / (n - 1)] * (n - 1) if n > 4 else [W / n] * n
            story.extend([Table([[Paragraph(fmt(c), small) for c in r] for r in rows], colWidths=widths, repeatRows=1,
                          style=[("GRID", (0, 0), (-1, -1), .3, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                 ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke)]), Spacer(1, 6)])
            rows.clear()
    for line in md.splitlines():
        if line.startswith("|"):
            if not re.fullmatch(r"[|:\- ]+", line): rows.append([c.strip() for c in line.strip("|").split("|")])
            continue
        flush()
        img = re.match(r"!\[.*?\]\((.+)\)", line)
        if img:
            i = Image(img[1]); i.drawHeight *= W / i.drawWidth; i.drawWidth = W; story.append(i)
        elif line.startswith("### "): story.append(Paragraph(fmt(line[4:]), s["Heading3"]))
        elif line.startswith("## "): story.append(Paragraph(fmt(line[3:]), s["Heading2"]))
        elif line.startswith("# "): story.append(Paragraph(fmt(line[2:]), s["Title"]))
        elif line.strip(): story.append(Paragraph(fmt(line), s["Normal"]))
    flush()
    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=32, bottomMargin=32)
    doc.build(story); return doc.page

def main():
    t = lambda df: df.to_markdown(index=False, disable_numparse=True)
    r = lambda f: pd.read_csv(f"outputs/{f}.csv", keep_default_na=False)
    audit = Path("docs/data_quality_audit.md").read_text()
    section = lambda a, b: audit.split(a)[1].split(b)[0].strip()
    con = duckdb.connect(); con.execute(Path("sql/00_clean.sql").read_text()); ans = []
    for i in range(1, 13):
        q = Path(f"sql/q{i:02d}.sql").read_text(); df = con.execute(q).df()
        val = "; ".join(", ".join(f"{k}={v:,.2f}" if isinstance(v, float) and v % 1 else f"{k}={int(v):,}" if not isinstance(v, str) else v
                                  for k, v in row.items()) for row in df.to_dict("records"))
        ans.append((f"Q{i}. " + q.split("\n")[0].split(". ", 1)[1], val))
    city = r("unit_economics_city")[["city", "bucket", "orders", "net_revenue", "rider", "store_cost", "cm_pre_store", "cm"]]
    e = pd.read_csv("outputs/experiment_results.csv", index_col=0)
    exp = pd.DataFrame([dict(metric=m, control=f"{x.control:,.3f}", free=f"{x.treatment:,.3f}", difference=f"{x['diff']:,.3f}",
                             CI_95=f"{x.ci_low:,.3f} to {x.ci_high:,.3f}", lift=f"{x.lift_pct:+.1f}%" if x.control > 0 else "n/a",
                             p="<0.001" if x.p_value < .001 else f"{x.p_value:.3f}") for m, x in e.iterrows()])
    b = pd.read_csv("outputs/bonus_night_vs_day.csv", index_col=0)
    md = Path("reports/report_template.md").read_text().format(
        dq=section("## 2. Issues and fixes", "## 3."), recon=section("## 3. Row reconciliation", "## 4."), city=t(city),
        be=t(r("breakeven")), sc=t(r("scenario_fee25").query("window=='weeks 1-8'").drop(columns="window")),
        answers=t(pd.DataFrame(ans, columns=["question", "answer"])), exp=t(exp),
        a=b.day_orders["ordered at night"], b=b.day_orders["never at night"],
        ai=Path("docs/ai_judgment.md").read_text().split("\n", 2)[2].strip())
    Path("REPORT.md").write_text(md)
    print("report pages", pdf(md, "reports/report.pdf"))
    pages = pdf(Path("reports/cfo_memo.md").read_text(), "reports/cfo_memo.pdf"); print("memo pages", pages)
    assert pages == 1

if __name__ == "__main__":
    main()
