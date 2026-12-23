"""Build report/report.pdf (A4, 11 pt, two pages at most).

Every number in the text and the table is read from the CSV files in results/,
so the report always matches the repository. Run src/evaluate.py first.
"""
import sys
from pathlib import Path

import matplotlib
from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import DATASET_PAGE, FACTORS, REPORT_DIR, RESULTS_DIR  # noqa: E402
from src.evaluate import read_csv  # noqa: E402

GITHUB = "https://github.com/abdullahmahmoudsaleh89-debug/cv-063-anti-aliasing."
EMBLEM = REPORT_DIR / "assets" / "al-farabi-emblem.png"
MAX_PAGES = 2
NAVY, RED = colors.HexColor("#1c3055"), colors.HexColor("#a5312c")
TINT, PALE = colors.HexColor("#eaf0f8"), colors.HexColor("#f8ecea")
LINK = "#1757ac"
MARGIN = 1.8 * cm
WIDTH = A4[0] - 2 * MARGIN
PADDING = 6  # ReportLab adds this many points inside each page margin


def register_fonts():
    """STIX ships with Matplotlib and contains the Greek letters we need."""
    folder = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    for name, file in (("Body", "STIXGeneral.ttf"), ("Body-Bold", "STIXGeneralBol.ttf"),
                       ("Body-Italic", "STIXGeneralItalic.ttf"), ("Body-BoldItalic", "STIXGeneralBolIta.ttf")):
        pdfmetrics.registerFont(TTFont(name, str(folder / file)))
    pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold",
                                  italic="Body-Italic", boldItalic="Body-BoldItalic")


def pipeline_diagram():
    """The two measurements: image quality (top row) and aliasing share (bottom row)."""
    height, box_h = 3.55 * cm, 1.25 * cm
    drawing = Drawing(WIDTH, height)

    def box(x, y, width, title, detail, fill=TINT, edge=NAVY):
        drawing.add(Rect(x, y, width, box_h, rx=4, ry=4, fillColor=fill, strokeColor=edge, strokeWidth=0.8))
        for text, dy, font, size in ((title, 0.74, "Body-Bold", 10.5), (detail, 0.30, "Body", 10)):
            drawing.add(String(x + width / 2, y + dy * cm, text, fontName=font, fontSize=size,
                               fillColor=colors.black, textAnchor="middle"))

    def arrow(x1, y1, x2, y2):
        drawing.add(Line(x1, y1, x2, y2, strokeColor=NAVY, strokeWidth=1))
        points = ([x2, y2, x2 - 4, y2 + 2.4, x2 - 4, y2 - 2.4] if y1 == y2
                  else [x2, y2, x2 - 2.4, y2 + 4, x2 + 2.4, y2 + 4])
        drawing.add(Polygon(points, fillColor=NAVY, strokeColor=NAVY, strokeWidth=0.5))

    gap = 0.42 * cm
    width = (WIDTH - 4 * gap) / 5
    x = [i * (width + gap) for i in range(5)]
    top, bottom = height - box_h - 2, 4
    box(x[0], top, width, "Image I", "8-bit grey")
    box(x[1], top, width, "Gaussian filter", "J = I * G")
    box(x[2], top, width, "Down-sample", "every s-th pixel")
    box(x[3], top, width, "Up-sample", "bicubic, same grid")
    box(x[4], top, width, "PSNR and SSIM", "compared with I")
    box(x[2], bottom, width, "DFT split of J", "at 1/(2s)", PALE, RED)
    box(x[3], bottom, width, "Down-sample", "both parts", PALE, RED)
    box(x[4], bottom, width, "Aliasing share", "false part, in %", PALE, RED)
    for i in range(4):
        arrow(x[i] + width, top + box_h / 2, x[i + 1], top + box_h / 2)
    for i in (2, 3):
        arrow(x[i] + width, bottom + box_h / 2, x[i + 1], bottom + box_h / 2)
    middle = x[1] + width / 2
    drawing.add(Line(middle, top, middle, bottom + box_h / 2, strokeColor=NAVY, strokeWidth=1))
    arrow(middle, bottom + box_h / 2, x[2], bottom + box_h / 2)
    return drawing


def draw_footer(canvas, document):
    canvas.saveState()
    left, right = MARGIN, A4[0] - MARGIN
    canvas.setStrokeColor(colors.HexColor("#c2c2c2"))
    canvas.setLineWidth(0.6)
    canvas.line(left, 1.25 * cm, right, 1.25 * cm)
    canvas.setFont("Body", 9.5)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawString(left, 0.82 * cm, "Al-Farabi University · COM404 Computer Vision · CV-063")
    canvas.drawRightString(right, 0.82 * cm, f"Page {document.page} of {MAX_PAGES}")
    canvas.restoreState()


def paragraph(text, style, **options):
    """Paragraph that never breaks a line inside "s = 4"."""
    return Paragraph(text.replace(" = ", "\u00a0=\u00a0"), style, **options)


def build():
    register_fonts()
    body = ParagraphStyle("body", fontName="Body", fontSize=11, leading=14.2, spaceAfter=5)
    title = ParagraphStyle("title", parent=body, fontName="Body-Bold", fontSize=17, leading=21, spaceAfter=2, textColor=NAVY)
    line = ParagraphStyle("line", parent=body, spaceAfter=0)
    heading = ParagraphStyle("heading", parent=body, fontName="Body-Bold", fontSize=12.5, leading=16,
                             spaceBefore=8, spaceAfter=3, textColor=NAVY, keepWithNext=1)
    step = ParagraphStyle("step", parent=body, leftIndent=16, bulletIndent=2, spaceAfter=2.5,
                          bulletFontName="Body", bulletFontSize=11)
    cell = ParagraphStyle("cell", parent=body, alignment=TA_CENTER, spaceAfter=0)
    caption = ParagraphStyle("caption", parent=body, spaceBefore=2, spaceAfter=6)

    # ---- numbers ----------------------------------------------------------
    mean = {(r["factor"], r["method"]): r for r in read_csv("metrics_summary.csv")}
    no_ruler = {(r["factor"], r["method"]): r for r in read_csv("metrics_summary_without_ruler.csv")}
    by_image = {(r["image"], r["factor"], r["method"]): r for r in read_csv("metrics_by_image.csv")}
    ruler = {(r["factor"], r["first_pixel"], r["method"]): r for r in read_csv("ruler_grid_position.csv")}
    data = dataset_energy()
    settings = [(image, factor) for image, factor, method in by_image if method == "none"]

    def wins(method, metric):
        return sum(by_image[i, f, method][metric] > by_image[i, f, "none"][metric] for i, f in settings)

    def count(number):
        return f"all {number}" if number == len(settings) else f"{number} of {len(settings)}"

    def gain(table, factor, method):
        return table[factor, method]["mean_psnr"] - table[factor, "none"]["mean_psnr"]

    tuned_sigmas = {f: sorted({by_image[i, f, "tuned"]["sigma"] for i, g in settings if g == f}) for f in FACTORS}
    alias = "mean_alias_percent"

    # ---- text -------------------------------------------------------------
    header = Table([[Image(str(EMBLEM), width=2.0 * cm, height=2.0 * cm, kind="proportional"), [
        paragraph("Sampling, aliasing and anti-aliasing filters", title),
        paragraph("Abdullah Mahmoud Saleh · Evening study · Project CV-063", line),
        paragraph(f'<a href="{GITHUB}" color="{LINK}">{GITHUB}</a>', line)]]],
        colWidths=[2.5 * cm, WIDTH - 2.5 * cm])
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("LINEBELOW", (0, 0), (-1, -1), 1.6, RED)]))
    story = [
        header,

        paragraph("1 · Problem", heading),
        paragraph(
            "When a photo is down-sampled, detail finer than the new pixel grid does not disappear. It returns as "
            "false coarse patterns (moiré). This project measures how much of the small image is false, and how well a "
            "Gaussian pre-filter prevents it, for anyone who resizes photos. Success means a lower "
            "<b>aliasing share</b> than plain down-sampling, without a lower PSNR or SSIM after up-sampling back.", body),

        paragraph("2 · Data", heading),
        paragraph(
            f'<a href="{DATASET_PAGE}" color="{LINK}">USC-SIPI Image Database, miscellaneous volume</a>. Six images '
            "with fine patterns: ruler, mandrill, aerial, stream and bridge (512 × 512), resolution chart (256 × 256) "
            "and airport (1024 × 1024), converted to 8-bit grey. "
            f"Between {min(data):.0f} % and {max(data):.0f} % of their variance is already above the new Nyquist limit "
            "at s = 2. Nothing is trained; the tuned σ of each image is chosen on the other five images only.", body),

        paragraph("3 · Method", heading),
    ]
    steps = [
        "<b>Filter</b> with a separable Gaussian G<sub rise='2' size='8'>σ</sub> (cut at 4σ, reflected borders). The "
        "baseline has no filter.",
        "<b>Down-sample</b> by s = 2, 4, 8. The Nyquist limit drops from 1/2 to 1/(2s) cycles/pixel, and a frequency f "
        "above it folds to |1/s − f|.",
        "<b>Nyquist σ = s/2.</b> The Gaussian gain is H(f) = exp(−2π²σ²f²), so H = 0.007 at f = 1/s, which folds to the "
        "widest false stripes, and H = 0.29 at the limit.",
        "<b>Other values:</b> σ/s from 0.15 to 1.00. The <b>tuned σ</b> has the best mean PSNR on the other five images.",
        "<b>Compare</b> after bicubic up-sampling (a = −0.5) with PSNR and SSIM (11\u00a0×\u00a011 window).",
        "<b>Aliasing share:</b> energy of the part of J above 1/(2s), after down-sampling, as a percentage of the total.",
    ]
    story += [paragraph(text, step, bulletText=f"{number}.") for number, text in enumerate(steps, 1)]
    story += [Spacer(1, 6), pipeline_diagram(), Spacer(1, 4)]

    labels = {"none": "No filter (baseline)", "nyquist": "Nyquist σ = s/2", "tuned": "Tuned σ"}
    columns = ["s", "Method", "σ", "PSNR (dB)", "SSIM", "Aliasing share (%)"]
    table_rows = [[paragraph(f'<font color="white"><b>{text}</b></font>', cell) for text in columns]]
    for factor in FACTORS:
        for method, label in labels.items():
            row = mean[factor, method]
            sigma = {"none": "–", "nyquist": f"{factor / 2:g}",
                     "tuned": " or ".join(f"{value:g}" for value in tuned_sigmas[factor])}[method]
            best = {metric: (min if metric == alias else max)(mean[factor, m][metric] for m in labels)
                    for metric in ("mean_psnr", "mean_ssim", alias)}
            values = [f"{row['mean_psnr']:.2f}", f"{row['mean_ssim']:.3f}", f"{row[alias]:.1f}"]
            values = [f"<b>{text}</b>" if row[metric] == best[metric] else text
                      for text, metric in zip(values, best)]
            table_rows.append([paragraph(text, cell) for text in (str(factor), label, sigma, *values)])
    table = Table(table_rows, colWidths=[1.2 * cm, 4.8 * cm, 2.6 * cm, 2.6 * cm, 2.2 * cm, 4.0 * cm], rowHeights=17)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("BACKGROUND", (0, 4), (-1, 6), TINT),
        ("LINEBELOW", (0, -1), (-1, -1), 1, NAVY), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    figure_width = WIDTH
    figure = Image(str(RESULTS_DIR / "report_figure.png"))
    figure.drawHeight = figure_width * figure.imageHeight / figure.imageWidth
    figure.drawWidth = figure_width
    chart = {method: by_image["5.1.13", 4, method]["alias_percent"] for method in labels}
    story += [
        KeepTogether([paragraph("4 · Results", heading),
                      paragraph("<b>Table 1.</b> Mean over the six images. Best value for each s in bold.", caption),
                      table]),
        Spacer(1, 6),
        KeepTogether([figure, paragraph(
            "<b>Figure 1.</b> Resolution chart at s = 4, close-ups and spectra. Aliasing share: "
            f"(b) {chart['none']:.1f} %, (c) {chart['nyquist']:.1f} %, (d) {chart['tuned']:.1f} %.", caption)]),

        paragraph("5 · Analysis", heading),
        paragraph(
            f"<b>What worked.</b> The Nyquist σ cut the aliasing share from {mean[4, 'none'][alias]:.1f} % to "
            f"{mean[4, 'nyquist'][alias]:.1f} % at s = 4 and raised PSNR by {gain(mean, 4, 'nyquist'):.1f} dB "
            f"(s = 4) and {gain(mean, 8, 'nyquist'):.1f} dB (s = 8). "
            f"<b>What failed.</b> At s = 2 it lost {-gain(mean, 2, 'nyquist'):.1f} dB, and SSIM fell in "
            f"{len(settings) - wins('nyquist', 'ssim')} of {len(settings)} cases, because it also blurs real detail "
            f"below the limit. The tuned σ, about 0.3s, raised PSNR in {count(wins('tuned', 'psnr'))} cases "
            f"but leaves more aliasing ({mean[4, 'tuned'][alias]:.1f} % at s = 4). So σ = s/2 suits images where moiré "
            "must not show, and 0.3s suits images that must stay close to the original. All tested values are in "
            "<i>results/sigma_curves.png</i>.", body),
        paragraph(
            "<b>Failure 1, ruler.</b> Its one-pixel lines are 16 pixels apart and start at pixel 0, so at s = 8 plain "
            f"sampling keeps every line: the mean grey level falls from {ruler[8, 0, 'none']['mean_original']:.0f} to "
            f"{ruler[8, 0, 'none']['mean_small']:.0f}. Starting one pixel later misses the grid and gives "
            f"{ruler[8, 1, 'none']['mean_small']:.0f}. With the Nyquist σ both starts give "
            f"{ruler[8, 0, 'nyquist']['mean_small']:.0f} to {ruler[8, 1, 'nyquist']['mean_small']:.0f}, but "
            f"{by_image['ruler.512', 8, 'nyquist']['alias_percent']:.0f} % aliasing remains, because the grid frequency "
            "1/16 is exactly the new limit. "
            "<b>Failure 2, chart.</b> In Figure 1b, groups of three bars become one or two false bars. The filter turns "
            "them into grey patches: the false bars are mostly gone, but the real ones cannot be recovered.", body),

        paragraph("6 · Limits and next step", heading),
        paragraph(
            "Six images are few, and the ruler has a strong effect on the means: without it, the PSNR gain of the "
            f"Nyquist σ at s = 4 is {gain(no_ruler, 4, 'nyquist'):.1f} dB instead of {gain(mean, 4, 'nyquist'):.1f} dB. "
            "Next step: replace the Gaussian with a windowed-sinc (Lanczos) filter, whose sharper cut-off should keep "
            "more real detail for the same aliasing share.", body),
        Spacer(1, 4),
        paragraph(
            "<b>Sources.</b> COM404 notes, Lectures 1 and 2; USC-SIPI Image Database; Wang et al. (2004), SSIM; "
            "Keys (1981), bicubic interpolation. <b>AI assistance.</b> Claude (Anthropic) wrote the code and drafted "
            "this report.", body),
    ]

    REPORT_DIR.mkdir(exist_ok=True)
    path = REPORT_DIR / "report.pdf"
    document = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=MARGIN - PADDING, rightMargin=MARGIN - PADDING,
                                 topMargin=1.2 * cm, bottomMargin=1.5 * cm, invariant=1,
                                 title="CV-063: Sampling, aliasing and anti-aliasing filters",
                                 author="Abdullah Mahmoud Saleh")
    document.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)
    if document.page > MAX_PAGES:
        raise SystemExit(f"The report has {document.page} pages; the limit is {MAX_PAGES}")
    return path, document.page


def dataset_energy():
    """Percentage of variance above the new Nyquist limit at s = 2, per image."""
    import csv
    with open(RESULTS_DIR / "dataset_summary.csv", encoding="utf-8") as handle:
        return [float(row["energy_above_nyquist_x2_percent"]) for row in csv.DictReader(handle)]


if __name__ == "__main__":
    output, pages = build()
    print(f"Saved {output} ({pages} pages)")
