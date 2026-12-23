"""Build report/report.pdf (A4, 11 pt, two pages at most).

Every number in the text and the table is read from the CSV files in results/,
so the report always matches the repository. Run src/evaluate.py first.
"""
import sys
from pathlib import Path

import matplotlib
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
MAX_PAGES = 2


def register_fonts():
    """STIX ships with Matplotlib and contains the Greek letters we need."""
    folder = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    for name, file in (("Body", "STIXGeneral.ttf"), ("Body-Bold", "STIXGeneralBol.ttf"),
                       ("Body-Italic", "STIXGeneralItalic.ttf"), ("Body-BoldItalic", "STIXGeneralBolIta.ttf")):
        pdfmetrics.registerFont(TTFont(name, str(folder / file)))
    pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold",
                                  italic="Body-Italic", boldItalic="Body-BoldItalic")


def build():
    register_fonts()
    body = ParagraphStyle("body", fontName="Body", fontSize=11, leading=14.6, spaceAfter=5)
    title = ParagraphStyle("title", parent=body, fontName="Body-Bold", fontSize=16, leading=20, spaceAfter=2)
    line = ParagraphStyle("line", parent=body, spaceAfter=0)
    heading = ParagraphStyle("heading", parent=body, fontName="Body-Bold", fontSize=12.5, leading=16,
                             spaceBefore=9, spaceAfter=3, textColor=colors.HexColor("#1757ac"), keepWithNext=1)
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
    story = [
        Paragraph("Sampling, aliasing and anti-aliasing filters", title),
        Paragraph("Abdullah Mahmoud Saleh · Evening study · Project CV-063 · COM404 Computer Vision", line),
        Paragraph(f'<a href="{GITHUB}" color="#1757ac">{GITHUB}</a>', line),

        Paragraph("1 · Problem", heading),
        Paragraph(
            "When a photo is down-sampled, detail finer than the new pixel grid does not disappear. It returns as "
            "false coarse patterns (moiré). This project measures how much of the small image is false, and how well a "
            "Gaussian pre-filter prevents it, for anyone who resizes photos. Success means a lower "
            "<b>aliasing share</b> than plain down-sampling, without a lower PSNR or SSIM after up-sampling back.", body),

        Paragraph("2 · Data", heading),
        Paragraph(
            f'<a href="{DATASET_PAGE}" color="#1757ac">USC-SIPI Image Database, miscellaneous volume</a>. Six images '
            "with fine patterns: ruler, mandrill, aerial, stream and bridge (512 × 512), resolution chart (256 × 256) "
            "and airport (1024 × 1024), converted to 8-bit grey. "
            f"Between {min(data):.0f} % and {max(data):.0f} % of their variance is already above the new Nyquist limit "
            "at s = 2. Nothing is trained; the tuned σ of each image is chosen on the other five images only.", body),

        Paragraph("3 · Method", heading),
    ]
    steps = [
        "Pre-filter: J = G<sub rise='2' size='8'>σ</sub> * I, separable Gaussian cut at 4σ, reflected borders. Baseline: no filter (σ = 0).",
        "Down-sample: keep every s-th pixel, s = 2, 4, 8. The Nyquist limit drops from 1/2 to 1/(2s) cycles/pixel, and "
        "a frequency f above it folds to |1/s − f|.",
        "<b>Nyquist σ = s/2.</b> The Gaussian gain is H(f) = exp(−2π²σ²f²). This σ gives H = 0.007 at f = 1/s, which "
        "folds to the widest false stripes, and H = 0.29 at the limit 1/(2s).",
        "Other values: σ/s = 0.15 to 1.00 (10 values). <b>Tuned σ</b>: highest mean PSNR on the other five images.",
        "Up-sample with bicubic interpolation (a = −0.5) on the same pixel grid; compute PSNR and SSIM (11\u00a0×\u00a011 window) "
        "against I.",
        "Aliasing share: split J with the DFT at 1/(2s), down-sample both parts, and divide the energy of the part above "
        "the limit by the energy of both.",
    ]
    story += [Paragraph(text, step, bulletText=f"{number}.") for number, text in enumerate(steps, 1)]

    labels = {"none": "No filter (baseline)", "nyquist": "Nyquist σ = s/2", "tuned": "Tuned σ"}
    header = ["s", "Method", "σ", "PSNR (dB)", "SSIM", "Aliasing share (%)"]
    table_rows = [[Paragraph(f"<b>{text}</b>", cell) for text in header]]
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
            table_rows.append([Paragraph(text, cell) for text in (str(factor), label, sigma, *values)])
    table = Table(table_rows, colWidths=[1.1 * cm, 4.6 * cm, 2.6 * cm, 2.6 * cm, 2.2 * cm, 4.0 * cm], rowHeights=18)
    rules = [("LINEABOVE", (0, 0), (-1, 0), 0.8, colors.black), ("LINEBELOW", (0, -1), (-1, -1), 0.8, colors.black),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 0),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    rules += [("LINEBELOW", (0, row), (-1, row), 0.4, colors.grey) for row in (0, 3, 6)]
    table.setStyle(TableStyle(rules))
    figure_width = 17.2 * cm
    figure = Image(str(RESULTS_DIR / "report_figure.png"))
    figure.drawHeight = figure_width * figure.imageHeight / figure.imageWidth
    figure.drawWidth = figure_width
    chart = {method: by_image["5.1.13", 4, method]["alias_percent"] for method in labels}
    story += [
        KeepTogether([Paragraph("4 · Results", heading),
                      Paragraph("<b>Table 1.</b> Mean over the six images. Best value for each s in bold.", caption),
                      table]),
        Spacer(1, 6),
        KeepTogether([figure, Paragraph(
            "<b>Figure 1.</b> Resolution chart at s = 4, close-ups and spectra. Aliasing share: "
            f"(b) {chart['none']:.1f} %, (c) {chart['nyquist']:.1f} %, (d) {chart['tuned']:.1f} %.", caption)]),

        Paragraph("5 · Analysis", heading),
        Paragraph(
            f"<b>What worked.</b> The Nyquist σ cut the aliasing share from {mean[4, 'none'][alias]:.1f} % to "
            f"{mean[4, 'nyquist'][alias]:.1f} % at s = 4 and raised PSNR by {gain(mean, 4, 'nyquist'):.1f} dB "
            f"(s = 4) and {gain(mean, 8, 'nyquist'):.1f} dB (s = 8). "
            f"<b>What failed.</b> At s = 2 it lost {-gain(mean, 2, 'nyquist'):.1f} dB, and SSIM fell in "
            f"{len(settings) - wins('nyquist', 'ssim')} of {len(settings)} cases, because it also blurs real detail "
            f"below the limit. The tuned σ, about 0.3s, raised PSNR in {count(wins('tuned', 'psnr'))} cases "
            f"but leaves more aliasing ({mean[4, 'tuned'][alias]:.1f} % at s = 4). So σ = s/2 suits images where moiré "
            "must not show, and 0.3s suits images that must stay close to the original. All tested values are in "
            "<i>results/sigma_curves.png</i>.", body),
        Paragraph(
            "<b>Failure 1, ruler.</b> Its one-pixel lines are 16 pixels apart and start at pixel 0, so at s = 8 plain "
            f"sampling keeps every line: the mean grey level falls from {ruler[8, 0, 'none']['mean_original']:.0f} to "
            f"{ruler[8, 0, 'none']['mean_small']:.0f}. Starting one pixel later misses the grid and gives "
            f"{ruler[8, 1, 'none']['mean_small']:.0f}. With the Nyquist σ both starts give "
            f"{ruler[8, 0, 'nyquist']['mean_small']:.0f} to {ruler[8, 1, 'nyquist']['mean_small']:.0f}, but "
            f"{by_image['ruler.512', 8, 'nyquist']['alias_percent']:.0f} % aliasing remains, because the grid frequency "
            "1/16 is exactly the new limit. "
            "<b>Failure 2, chart.</b> In Figure 1b, groups of three bars become one or two false bars. The filter turns "
            "them into grey patches: the false bars are mostly gone, but the real ones cannot be recovered.", body),

        Paragraph("6 · Limits and next step", heading),
        Paragraph(
            "Six images are few, and the ruler has a strong effect on the means: without it, the PSNR gain of the "
            f"Nyquist σ at s = 4 is {gain(no_ruler, 4, 'nyquist'):.1f} dB instead of {gain(mean, 4, 'nyquist'):.1f} dB. "
            "Next step: replace the Gaussian with a windowed-sinc (Lanczos) filter, whose sharper cut-off should keep "
            "more real detail for the same aliasing share.", body),
    ]

    REPORT_DIR.mkdir(exist_ok=True)
    path = REPORT_DIR / "report.pdf"
    document = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=1.9 * cm, rightMargin=1.9 * cm,
                                 topMargin=1.5 * cm, bottomMargin=1.4 * cm, invariant=1,
                                 title="CV-063: Sampling, aliasing and anti-aliasing filters",
                                 author="Abdullah Mahmoud Saleh")
    document.build(story)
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
