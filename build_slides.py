"""
Builds the slide deck in two formats from one set of content:
  slides/Smoke_Days_at_School.pptx  (editable: open in PowerPoint, Keynote or Google Slides)
  slides/Smoke_Days_at_School.pdf   (print-ready, via headless Chrome)
Run after analysis.py:  python build_slides.py
"""
import base64
import html
import os
import re
import subprocess

import qrcode
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

REPO_URL = "https://github.com/tirthsuba15/alameda-smoke-days"
AUTHOR = "Irvington AI/ML Club"
EVENT = "Bay Area Winter Research Showcase · December 11, 2026"

SMOKE = "D55E00"
INK = "1A1A1A"
MUTED = "5A5A5A"

SLIDES = [
    {"kind": "title",
     "title": "Smoke Days at School",
     "subtitle": "How wildfire smoke changed Alameda County's air, 2000–2024"},

    {"kind": "text", "label": "Research question",
     "title": "How much has wildfire smoke increased unhealthy air days in Alameda County, "
              "and how many school days has it affected?",
     "bullets": [
         "An AQI above 100 is unhealthy for sensitive groups, which includes children and people with asthma (EPA).",
         "Students can't choose to stay indoors. Schools decide whether recess, PE and sports go on.",
         "Smoke from the 2018 Camp Fire closed schools across the Bay Area. Is that becoming normal?",
     ]},

    {"kind": "text", "label": "Data",
     "title": "25 years of daily air quality from the EPA",
     "bullets": [
         "Source: U.S. EPA AirData, “Daily AQI by County” (aqs.epa.gov/aqsweb/airdata). Public data.",
         "9,132 days for Alameda County, January 2000 to December 2024 (2025 is not published yet).",
         "Variables: date, daily AQI (worst monitor in the county), and the pollutant that set the AQI.",
         "School days: an approximate Tri-Valley calendar (weekdays mid-August to early June, minus breaks).",
     ]},

    {"kind": "text", "label": "Method",
     "title": "Label every bad-air day by its likely cause",
     "bullets": [
         "1. Flag unhealthy days: AQI above 100. That gives 309 days.",
         "2. Label the cause: particle pollution in June–October means wildfire smoke, in November–February "
         "it means wood burning, and ozone means summer smog. Exceptions: the Camp Fire (Nov 2018) and July 4 fireworks.",
         "3. Check the labels: group smoke days into fire events. The worst ones match known fires "
         "(Camp, Tubbs, SCU/LNU, Glass).",
         "4. Compare 2000–2014 with 2015–2024 using a Mann-Whitney U test and a Poisson rate test (Python, pandas, SciPy).",
     ]},

    {"kind": "chart", "label": "Result 1", "image": "figures/1_unhealthy_days_by_year.png",
     "takeaway": "Smoke caused 2% of bad-air days in 2000–2014 but 34% in 2015–2024. "
                 "Wood-burning days fell from 4.7 to 0.9 a year."},

    {"kind": "chart", "label": "Result 2", "image": "figures/2_worst_aqi_heatmap.png",
     "takeaway": "The 3 worst air days in 25 years were all wildfire smoke: "
                 "the 2018 Camp Fire (AQI 248 and 228) and the 2020 SCU/LNU fires (AQI 243)."},

    {"kind": "chart", "label": "Result 3", "image": "figures/3_unhealthy_school_days.png",
     "takeaway": "27 school days had unhealthy smoky air, and all of them came after fall 2017. "
                 "On 16 of them the AQI was above 150, unhealthy for everyone."},

    {"kind": "stats", "label": "Results in numbers",
     "title": "2015–2024 compared with 2000–2014",
     "stats": [
         ("0.3 → 3.9", "smoke days per year", "Mann-Whitney U, p = 0.008"),
         ("0.13 → 0.90", "wildfire smoke events per year", "Poisson rate test, p = 0.003"),
         ("2% → 34%", "share of bad-air days caused by smoke", "11 events, 43 smoke days"),
         ("27", "school days with smoky, unhealthy air", "16 above AQI 150"),
     ]},

    {"kind": "text", "label": "Limitations",
     "title": "What this study can't tell us",
     "bullets": [
         "County AQI is the worst monitor that day, not the air in every neighborhood or classroom.",
         "“Smoke” is inferred from the season and pollutant, not measured directly. NOAA satellite smoke maps would confirm it.",
         "The school calendar is approximate. Real district calendars differ by a few days each year.",
         "Smoke comes in a few huge events (2017, 2018, 2020), so 10 years is a short window to call it a trend.",
     ]},

    {"kind": "conclusion", "label": "Conclusion",
     "title": "The Bay Area cleaned up the pollution it controls. "
              "Wildfire smoke from outside is now a top cause of bad-air days, and it arrives during the school year.",
     "bullets": [
         "Plan for fall smoke like a fire drill: AQI-based rules for recess, PE and sports.",
         "Put HEPA air cleaners in classrooms before fire season.",
         "Check the AQI on AirNow.gov every day from August to November.",
     ],
     "ack": "Data: U.S. EPA AirData; CAL FIRE incident records. "
            "AI use: Claude helped write and debug the Python code; all results were checked against the raw EPA data and known fire dates."},
]


def make_qr(path="slides/qr.png"):
    img = qrcode.make(REPO_URL, box_size=12, border=2)
    img.save(path)
    return path


# ---------- PDF (HTML printed by Chrome) ----------
CSS_TEMPLATE = """
@page { size: 13.333in 7.5in; margin: 0 }
* { box-sizing: border-box; margin: 0 }
body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: #%(ink)s }
.s { width: 13.333in; height: 7.5in; padding: 0.6in 0.75in; position: relative; page-break-after: always;
     display: flex; flex-direction: column; overflow: hidden }
.bar { position: absolute; left: 0; top: 0; bottom: 0; width: 0.22in; background: #%(smoke)s }
.label { font-size: 15pt; font-weight: 700; color: #%(smoke)s; text-transform: uppercase; letter-spacing: .08em }
h1 { font-size: 34pt; line-height: 1.15; margin-top: .15in; max-width: 11.5in }
ul { list-style: none; padding: 0; margin-top: .4in }
li { font-size: 21pt; line-height: 1.3; margin-bottom: .22in; padding-left: .35in; position: relative; max-width: 11.3in }
li.n { padding-left: 0 }
li.n:before { display: none }
li:before { content: ""; position: absolute; left: 0; top: .17in; width: .14in; height: .14in; background: #%(smoke)s }
.chart { flex: 1; display: flex; align-items: center; justify-content: center; min-height: 0; margin-top: .1in }
.chart img { max-width: 100%%; max-height: 100%%; }
.take { font-size: 20pt; line-height: 1.3; font-weight: 600; border-left: 6px solid #%(smoke)s; padding-left: .2in; margin-top: .15in }
.title h1 { font-size: 64pt; margin-top: 1.4in }
.title .sub { font-size: 28pt; color: #%(muted)s; margin-top: .25in; max-width: 8.5in }
.title .who { font-size: 20pt; margin-top: auto }
.qr { position: absolute; right: .75in; bottom: .6in; text-align: center; font-size: 12pt; color: #%(muted)s }
.qr img { width: 2in; display: block; margin-bottom: .05in }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: .35in .6in; margin-top: .45in }
.num { font-size: 50pt; font-weight: 800; color: #%(smoke)s; line-height: 1 }
.what { font-size: 20pt; margin-top: .08in }
.test { font-size: 14pt; color: #%(muted)s; margin-top: .04in }
.concl h1 { font-size: 28pt }
.concl ul { margin-top: .3in; max-width: 9.3in }
.concl li { font-size: 19pt }
.ack { font-size: 12pt; color: #%(muted)s; margin-top: auto; max-width: 8.6in; line-height: 1.35 }
"""
CSS = CSS_TEMPLATE % {"ink": INK, "smoke": SMOKE, "muted": MUTED}
# Ink-saving print version: black/grey text, no side bar, light heatmap
PRINT_CSS = (CSS_TEMPLATE % {"ink": "000000", "smoke": "333333", "muted": "555555"}
             + ".bar { display: none } .take { border-left: 3px solid #999 }")
PRINT_IMAGES = {"figures/2_worst_aqi_heatmap.png": "figures/2_worst_aqi_heatmap_print.png"}


def b64(path):
    return "data:image/png;base64," + base64.b64encode(open(path, "rb").read()).decode()


def build_html(qr, printable=False):
    e = html.escape
    out = []
    for s in SLIDES:
        k = s["kind"]
        if k == "title":
            out.append(f'<div class="s title"><div class="bar"></div><h1>{e(s["title"])}</h1>'
                       f'<div class="sub">{e(s["subtitle"])}</div>'
                       f'<div class="who"><b>{e(AUTHOR)}</b><br>{e(EVENT)}</div>'
                       f'<div class="qr"><img src="{b64(qr)}">Scan for code &amp; data</div></div>')
        elif k == "text":
            lis = "".join(f'<li class="{"n" if re.match(r"\d+\. ", b) else ""}">{e(b)}</li>' for b in s["bullets"])
            out.append(f'<div class="s"><div class="bar"></div><div class="label">{e(s["label"])}</div>'
                       f'<h1>{e(s["title"])}</h1><ul>{lis}</ul></div>')
        elif k == "chart":
            out.append(f'<div class="s"><div class="bar"></div><div class="label">{e(s["label"])}</div>'
                       f'<div class="chart"><img src="{b64(PRINT_IMAGES.get(s["image"], s["image"]) if printable else s["image"])}"></div>'
                       f'<div class="take">{e(s["takeaway"])}</div></div>')
        elif k == "stats":
            cells = "".join(f'<div><div class="num">{e(n)}</div><div class="what">{e(w)}</div>'
                            f'<div class="test">{e(t)}</div></div>' for n, w, t in s["stats"])
            out.append(f'<div class="s"><div class="bar"></div><div class="label">{e(s["label"])}</div>'
                       f'<h1>{e(s["title"])}</h1><div class="grid">{cells}</div></div>')
        elif k == "conclusion":
            lis = "".join(f"<li>{e(b)}</li>" for b in s["bullets"])
            out.append(f'<div class="s concl"><div class="bar"></div><div class="label">{e(s["label"])}</div>'
                       f'<h1>{e(s["title"])}</h1><ul>{lis}</ul><div class="ack">{e(s["ack"])}</div>'
                       f'<div class="qr"><img src="{b64(qr)}">{e(REPO_URL.replace("https://", ""))}</div></div>')
    css = PRINT_CSS if printable else CSS
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{''.join(out)}</body></html>"


def build_pdf(html_path, pdf_path):
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={os.path.abspath(pdf_path)}", "file://" + os.path.abspath(html_path)],
                   check=True, capture_output=True)


# ---------- PPTX (editable) ----------
def rgb(h):
    return RGBColor.from_string(h)


def textbox(slide, x, y, w, h, text, size, bold=False, color=INK):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size, p.font.bold, p.font.color.rgb, p.font.name = Pt(size), bold, rgb(color), "Helvetica"
    return tf


def bullets(slide, x, y, w, h, items, size):
    mark = lambda t: t if re.match(r"\d+\. ", t) else "• " + t
    tf = textbox(slide, x, y, w, h, mark(items[0]), size)
    for it in items[1:]:
        p = tf.add_paragraph()
        p.text = mark(it)
        p.font.size, p.font.color.rgb, p.font.name = Pt(size), rgb(INK), "Helvetica"
        p.space_before = Pt(14)


def build_pptx(path, qr):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    for s in SLIDES:
        sl = prs.slides.add_slide(blank)
        bar = sl.shapes.add_shape(1, 0, 0, Inches(0.22), prs.slide_height)
        bar.fill.solid(); bar.fill.fore_color.rgb = rgb(SMOKE); bar.line.fill.background()
        k = s["kind"]
        if k == "title":
            textbox(sl, 0.75, 1.9, 10, 1.2, s["title"], 60, True)
            textbox(sl, 0.75, 3.2, 8.5, 1.2, s["subtitle"], 26, color=MUTED)
            textbox(sl, 0.75, 6.0, 8, 0.9, f"{AUTHOR}\n{EVENT}", 18)
            sl.shapes.add_picture(qr, Inches(10.6), Inches(4.4), Inches(2))
            textbox(sl, 10.4, 6.45, 2.4, 0.4, "Scan for code & data", 11, color=MUTED)
            continue
        textbox(sl, 0.75, 0.5, 8, 0.4, s["label"].upper(), 15, True, SMOKE)
        if k == "text":
            textbox(sl, 0.75, 0.9, 11.8, 1.8, s["title"], 32, True)
            bullets(sl, 0.75, 2.9, 11.6, 4, s["bullets"], 20)
        elif k == "chart":
            sl.shapes.add_picture(s["image"], Inches(1.4), Inches(0.95), height=Inches(5.0))
            textbox(sl, 0.75, 6.1, 11.8, 1.1, s["takeaway"], 19, True)
        elif k == "stats":
            textbox(sl, 0.75, 0.9, 11.8, 0.9, s["title"], 32, True)
            for i, (n, w, t) in enumerate(s["stats"]):
                x, y = 0.75 + (i % 2) * 6.1, 2.2 + (i // 2) * 2.4
                textbox(sl, x, y, 5.8, 0.9, n, 46, True, SMOKE)
                textbox(sl, x, y + 0.95, 5.8, 0.5, w, 19)
                textbox(sl, x, y + 1.45, 5.8, 0.4, t, 13, color=MUTED)
        elif k == "conclusion":
            textbox(sl, 0.75, 0.9, 11.8, 1.9, s["title"], 26, True)
            bullets(sl, 0.75, 2.9, 9.2, 2.5, s["bullets"], 18)
            textbox(sl, 0.75, 6.2, 8.6, 0.9, s["ack"], 11, color=MUTED)
            sl.shapes.add_picture(qr, Inches(10.6), Inches(4.4), Inches(2))
            textbox(sl, 10.0, 6.45, 3.2, 0.4, REPO_URL.replace("https://", ""), 10, color=MUTED)
    prs.save(path)


if __name__ == "__main__":
    os.makedirs("slides", exist_ok=True)
    qr = make_qr()
    open("slides/deck.html", "w").write(build_html(qr))
    build_pdf("slides/deck.html", "slides/Smoke_Days_at_School.pdf")
    open("slides/deck_print.html", "w").write(build_html(qr, printable=True))
    build_pdf("slides/deck_print.html", "slides/Smoke_Days_at_School_PRINT.pdf")
    build_pptx("slides/Smoke_Days_at_School.pptx", qr)
    print("Built slides/Smoke_Days_at_School.pdf and .pptx")
