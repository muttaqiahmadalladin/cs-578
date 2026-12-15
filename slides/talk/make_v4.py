"""Build slides/talk/578ppt_v4.pptx from 578ppt_v2.pptx (v2 is read, never written).

    python slides/talk/make_v4.py

Keeps v2's master, fonts, colours, header, footer and page numbers. The speaker notes are read
from VIDEO_SCRIPT.md (the words under each "## Slide N:" heading), so the notes and the script
cannot drift apart. Every number on the slides is from results/kaxis/tie_rules.json or
results/kaxis/judge_map.json, except -4.65 on slide 12 (appendix on scores handed out at random) and the
made-up examples on slides 3 to 7 and 16. VIDEO_SCRIPT.md has the table of sources.
"""
import copy
import re
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import (XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION,
                             XL_MARKER_STYLE, XL_TICK_LABEL_POSITION, XL_TICK_MARK)
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).parent
FONT = "Libre Franklin"
INK, GOLD, SAND, GREY, RULE, WHITE = (RGBColor.from_string(c) for c in
                                      ("1A1A1A", "8E6F3E", "CFB991", "55555A", "DEDBD4", "FFFFFF"))
LEFT = 0.889   # inches, v2's left margin
WIDE = 11.55   # usable width
MINUS = "−"

# ---------------------------------------------------------------- numbers
# MATH, 417 mixed pools: judge, AUROC one call, change one -> five, CI low, CI high,
# top tie one, top tie five, accuracy one, accuracy five (drawing a paper)
MATH = [
    ("GPT Luna", 0.520, -3.49, -6.32, -0.66, 83.3, 40.8, 34.20, 30.72),
    ("GPT Terra", 0.741, 7.33, 4.63, 10.13, 58.1, 20.1, 53.09, 60.42),
    ("Terra thinking", 0.965, 4.72, 3.55, 5.94, 13.5, 3.8, 94.40, 99.12),
    ("Sol thinking", 0.980, 2.77, 1.95, 3.66, 8.7, 3.8, 96.43, 99.19),
]
MUL = [  # multiplication, 66 mixed pools
    ("Gemini", 0.683, 29.29, 22.07, 36.27),
    ("GPT Luna", 0.546, -4.52, -11.30, 2.78),
    ("Jev", 0.691, 0.15, -4.23, 4.69),
]
JUDGES7 = ["Luna", "Terra", "Terra thinking", "Sol thinking", "Gemini", "Luna ", "Jev"]
VOTE = [9.69, 6.23, 2.37, 1.41, 18.29, 10.44, 3.52]       # tie_rules.json, "vote one"
COUNT_GAIN = [3.67, 3.32, 0.66, 0.29, 14.10, 5.20, 1.97]  # "count minus draw, one"
PLURALITY, RANDOM = 43.88, 37.37
BY_RANK = {  # tie_rules.json, "by rank", change in the vote: most popular, in between, least popular
    "GPT Luna": (-13.33, 0.49, 6.28),
    "GPT Terra": (-10.40, -0.56, 5.98),
    "Terra thinking": (-4.05, 0.65, 3.10),
    "Sol thinking": (-0.88, -0.08, 1.45),
}

TITLES = {
    1: ("A Tie Is a Vote", "The hidden majority vote in Best-of-N selection"),
    2: ("What picture should you keep in mind?", "A class of ten students and one teacher"),
    3: ("Can the judge be wrong?", "Yes. The usual fix is to ask it again and average the scores"),
    4: ("What if two answers get the same score?", "That is a tie, and we have to break it somehow"),
    5: ("Why is a tie a hidden vote?", "Drawing a paper lets the copies count"),
    6: ("What does asking the judge again do?", "It breaks the tie, and the vote goes with it"),
    7: ("When does losing a tie hurt?", "When the right answer is the popular one"),
    8: ("How did we test this?", "Real math problems, real judges, the same answers for every judge"),
    9: ("Is the hidden vote really there?", "Yes, for every judge in our experiment"),
    10: ("Why are ties so common?", "These judges mostly use two scores: 0 and 100"),
    11: ("What did five calls do to the weakest judge?", "It got worse"),
    12: ("Is that loss just the lost vote?", "It is about what losing the vote alone would predict"),
    13: ("What did five calls do to the better judges?", "All three gained"),
    14: ("Did the real data follow that idea?", "Yes: the vote protects popular answers, right or wrong"),
    15: ("Does the judge's skill alone decide it?", "No. Two judges with the same skill, very different gains"),
    16: ("Can we use the vote on purpose?", "Yes: the count rule"),
    17: ("Does the count rule help?", "Yes, with one call, and it costs no extra calls"),
    18: ("Does the count rule rescue a weak judge?", "No"),
    19: ("How do you know if your judge is good enough?", "Test it against a majority vote first"),
    20: ("Does the check work?", "It turned the weak judge away and kept the good ones"),
    21: ("What did we not show?", "One clear loss, one weak judge, one narrow setting"),
    22: ("What should you do?", "Four steps"),
    23: ("What should you remember?", "A tie is a vote"),
}


def read_notes():
    """The spoken words under each '## Slide N:' heading of VIDEO_SCRIPT.md."""
    out, n = {}, None
    for line in (HERE / "VIDEO_SCRIPT.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"## Slide (\d+): (.*)", line)
        if m:
            n = int(m.group(1))
            out[n] = {"title": m.group(2).strip(), "paras": []}
        elif line.startswith("## ") or line.strip() == "---":
            n = None
        elif n and line.strip() and not line.startswith(("**", "|", ">", "#")):
            out[n]["paras"].append(line.strip())
    return out


# ---------------------------------------------------------------- helpers
def set_font(font, size=None, color=None, bold=None, italic=None):
    font.name = FONT
    if size is not None:
        font.size = Pt(size)
    if color is not None:
        font.color.rgb = color
    if bold is not None:
        font.bold = bold
    if italic is not None:
        font.italic = italic
    rpr = font._element if font._element.tag == qn("a:rPr") else None
    if rpr is not None:  # east-asian and complex-script faces, as in v2
        for tag in ("a:ea", "a:cs"):
            el = rpr.find(qn(tag))
            if el is None:
                el = etree.SubElement(rpr, qn(tag))
            el.set("typeface", FONT)


def text(slide, x, y, w, h, paras, size=18, color=INK, bold=False, italic=False,
         align=PP_ALIGN.LEFT, line=None, anchor=MSO_ANCHOR.TOP, name=None):
    """paras: a string, or a list of paragraphs; a paragraph is a string or a list of
    (text, {overrides}) runs. Sizes in points, boxes in inches."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(paras, str):
        paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = Pt(line if line else round(size * 1.3, 1))
        runs = [(para, {})] if isinstance(para, str) else para
        for t, over in runs:
            r = p.add_run()
            r.text = t
            kw = dict(size=size, color=color, bold=bold, italic=italic)
            kw.update(over)
            set_font(r.font, **kw)
    return box


def rect(slide, x, y, w, h, fill=WHITE, border=RULE, width=1.0, shape=MSO_SHAPE.RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    s.shadow.inherit = False
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if border is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = border
        s.line.width = Pt(width)
    return s


def label(shape, words, size=14, color=WHITE, bold=True):
    tf = shape.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = words
    set_font(r.font, size=size, color=color, bold=bold)


def bar(slide, x, y, h, color=SAND, width=3.0, name=None):
    """v2's vertical accent rule."""
    c = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x), Inches(y + h))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    if name:
        c.name = name
    return c


def hline(slide, x, y, w, color=RULE, width=3.0, dash=False):
    c = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x + w), Inches(y))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    if dash:
        c.line.dash_style = MSO_LINE.DASH
    return c


def arrow(slide, x, y, w=0.6, h=0.36, color=SAND, down=False):
    return rect(slide, x, y, w, h, fill=color, border=None,
                shape=MSO_SHAPE.DOWN_ARROW if down else MSO_SHAPE.RIGHT_ARROW)


def paper(slide, x, y, words="", fill=INK, w=0.62, h=0.8, size=15, color=WHITE, border=None):
    """One sample: a sheet of paper with a folded corner."""
    s = rect(slide, x, y, w, h, fill=fill, border=border, shape=MSO_SHAPE.FOLDED_CORNER)
    if words:
        label(s, words, size=size, color=color)
    return s


def papers(slide, x, y, fills, words="90", gap=0.14, w=0.62, h=0.8, size=15, extra_gap_before=()):
    """A row of papers. Returns the x after the last one."""
    for i, f in enumerate(fills):
        if i in extra_gap_before:
            x += 0.4
        paper(slide, x, y, words, fill=f, w=w, h=h, size=size, color=INK if f == SAND else WHITE)
        x += w + gap
    return x - gap


def card(slide, x, y, w, h, head, big, small, gold=False, big_size=26, pic=None):
    rect(slide, x, y, w, h, border=GOLD if gold else RULE, width=2.0 if gold else 1.0)
    if not gold:
        hline(slide, x, y + 0.02, w)
    text(slide, x + 0.25, y + 0.2, w - 0.5, 0.3, head, size=16, color=GOLD if gold else GREY, bold=gold)
    yy = y + 0.6
    if pic:
        pic(x + 0.25, yy)
        yy += 0.82
    text(slide, x + 0.25, yy, w - 0.5, 0.5, big, size=big_size, bold=True)
    text(slide, x + 0.25, yy + big_size / 72 * 1.3 + 0.12, w - 0.5, 0.7, small, size=15, color=GREY, line=20)


def question(slide, y, words, size=22, h=0.45, color=GOLD, italic=True):
    bar(slide, LEFT + 0.02, y, h)
    text(slide, LEFT + 0.26, y, WIDE - 0.3, h, words, size=size, color=color, italic=italic,
         line=size * 1.3, anchor=MSO_ANCHOR.MIDDLE)


def bullets(slide, items, size=20, start=1.98, numbered=False, gap=0.25):
    """v2's takeaway style: a sand rule, then the sentence. items: (text, lines)."""
    y = start
    for k, (words, lines) in enumerate(items):
        h = lines * size * 1.4 / 72
        bar(slide, LEFT + 0.02, y, h)
        runs = [(f"{k + 1}.  ", {"bold": True, "color": GOLD})] if numbered else []
        runs += words if isinstance(words, list) else [(words, {})]
        text(slide, LEFT + 0.26, y, WIDE - 0.3, h, [runs], size=size, line=size * 1.4)
        y += h + gap
    return y


def panel(slide, x, items, w=3.5, y0=1.98, note=None, note_y=5.6):
    bar(slide, x - 0.2, 1.98, 4.3, color=RULE, width=1.0)
    for y, head, colr, body in items:
        text(slide, x, y, w, 0.3, head, size=16, bold=True, color=colr)
        text(slide, x, y + 0.34, w, 0.8, body, size=14, color=GREY, line=19)
    if note:
        text(slide, x, note_y, w, 0.8, note, size=13, color=GREY, italic=True, line=18)


def big_number(slide, x, y, w, big, unit, colr, who, sub=None, size=64):
    text(slide, x, y, w, 1.1, [[(big, {}), ("  " + unit, {"size": 22, "italic": False, "color": GREY})]],
         size=size, color=colr, italic=True, line=size * 1.15)
    text(slide, x, y + size / 72 * 1.15 + 0.1, w, 0.35, who, size=18, color=INK, line=24)
    if sub:
        text(slide, x, y + size / 72 * 1.15 + 0.1 + 0.4 * (1 + (len(who) * 0.115 > w)), w, 0.7, sub,
             size=15, color=GREY, line=20)


def chart_font(obj, size=12, color=GREY, bold=False):
    set_font(obj.font, size=size, color=color, bold=bold)


def axis_title(axis, words, size=13):
    axis.has_title = True
    tf = axis.axis_title.text_frame
    tf.text = words
    set_font(tf.paragraphs[0].runs[0].font, size=size, color=GREY, bold=False)


def soften(axis, gridlines):
    axis.format.line.color.rgb = RULE
    axis.has_major_gridlines = gridlines
    if gridlines:
        axis.major_gridlines.format.line.color.rgb = RGBColor.from_string("ECE9E3")
        axis.major_gridlines.format.line.width = Pt(0.75)
    axis.major_tick_mark = XL_TICK_MARK.NONE
    axis.minor_tick_mark = XL_TICK_MARK.NONE
    chart_font(axis.tick_labels, 12)


def err_bars(series, plus, minus, color):
    """Custom vertical error bars (95% intervals) on an XY series."""
    C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
    A = "http://schemas.openxmlformats.org/drawingml/2006/main"

    def lit(tag, vals):
        pts = "".join(f'<c:pt idx="{i}"><c:v>{v:.4f}</c:v></c:pt>' for i, v in enumerate(vals))
        return f'<c:{tag}><c:numLit><c:formatCode>General</c:formatCode><c:ptCount val="{len(vals)}"/>{pts}</c:numLit></c:{tag}>'

    xml = (f'<c:errBars xmlns:c="{C}" xmlns:a="{A}"><c:errDir val="y"/><c:errBarType val="both"/>'
           f'<c:errValType val="cust"/><c:noEndCap val="0"/>{lit("plus", plus)}{lit("minus", minus)}'
           f'<c:spPr><a:ln w="15875"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:ln></c:spPr>'
           f'</c:errBars>')
    series._element.find(qn("c:xVal")).addprevious(etree.fromstring(xml))


def plot_box(chart, x, y, w, h):
    """Fix the inner plot area as fractions of the chart frame."""
    C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
    pa = chart._chartSpace.find(".//" + qn("c:plotArea"))
    old = pa.find(qn("c:layout"))
    if old is not None:
        pa.remove(old)
    xml = (f'<c:layout xmlns:c="{C}"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/>'
           f'<c:yMode val="edge"/><c:x val="{x}"/><c:y val="{y}"/><c:w val="{w}"/><c:h val="{h}"/>'
           f'</c:manualLayout></c:layout>')
    pa.insert(0, etree.fromstring(xml))


def columns(slide, x, y, w, h, cats, series, ymin, ymax, unit, ytitle, fmt='0.0', legend=True,
            point_colors=None, gap=70, overlap=-8, box=(0.12, 0.13, 0.85, 0.70), cat_size=13, label_size=12,
            axis_fmt=None):
    """A clustered column chart. series: (name, values, colour). point_colors: one colour per bar,
    for a chart with one series. Returns the chart frame and the box, for lines drawn on top."""
    cd = CategoryChartData()
    cd.categories = cats
    for name, vals, _ in series:
        cd.add_series(name, vals)
    gf = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.font.name = FONT
    ch.has_title = False
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        chart_font(ch.legend, 13, INK)
    xa, ya = ch.category_axis, ch.value_axis
    soften(xa, False)
    soften(ya, True)
    chart_font(xa.tick_labels, cat_size, INK)
    xa.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    ya.minimum_scale, ya.maximum_scale, ya.major_unit = ymin, ymax, unit
    ya.tick_labels.number_format, ya.tick_labels.number_format_is_linked = axis_fmt or fmt, False
    axis_title(ya, ytitle)
    plot = ch.plots[0]
    plot.gap_width, plot.overlap = gap, overlap
    plot.has_data_labels = True
    lab = fmt.replace('0"%"', '0.0"%"') if fmt == '0"%"' else fmt
    plot.data_labels.number_format, plot.data_labels.number_format_is_linked = lab, False
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    chart_font(plot.data_labels, label_size, INK)
    for ser, (_, vals, colr) in zip(plot.series, series):
        ser.invert_if_negative = False
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = colr
        ser.format.line.fill.background()
        if point_colors:
            for i, c in enumerate(point_colors):
                pt = ser.points[i]
                pt.format.fill.solid()
                pt.format.fill.fore_color.rgb = c
                pt.format.line.fill.background()
    plot_box(ch, *box)
    return gf


def level_line(slide, frame, box, value, ymin, ymax, words, color=GOLD, left=False):
    """A dashed line across a chart at one value, with a label at its right end."""
    x, y, w, h = frame
    bx, by, bw, bh = box
    yy = y + h * (by + bh * (1 - (value - ymin) / (ymax - ymin)))
    hline(slide, x + w * bx, yy, w * bw, color=color, width=1.75, dash=True)
    if left:
        text(slide, x + w * bx + 0.08, yy - 0.3, 2.95, 0.26, words, size=12, color=color, bold=True)
    else:
        text(slide, x + w * (bx + bw) - 3.0, yy - 0.3, 2.95, 0.26, words, size=12, color=color, bold=True,
             align=PP_ALIGN.RIGHT)


# ---------------------------------------------------------------- build the frame slides
SCRIPT = read_notes()
assert sorted(SCRIPT) == sorted(TITLES), "VIDEO_SCRIPT.md and TITLES list different slides"
for n, (title, _) in TITLES.items():
    assert SCRIPT[n]["title"] == title, f"slide {n}: title differs from VIDEO_SCRIPT.md"

prs = Presentation(HERE / "578ppt_v2.pptx")
old = list(prs.slides)
template = old[6]  # v2's last slide: title, subtitle, body, footer, page number
frame = [el for el in template._element.find(qn("p:cSld")).find(qn("p:spTree"))
         if el.tag in (qn("p:sp"), qn("p:cxnSp"))]
frame = frame[:2] + frame[-4:]  # title, subtitle, and the four footer shapes


def new_slide(n):
    s = prs.slides.add_slide(template.slide_layout)
    src_c, dst_c = template._element.find(qn("p:cSld")), s._element.find(qn("p:cSld"))
    if src_c.find(qn("p:bg")) is not None and dst_c.find(qn("p:bg")) is None:
        dst_c.insert(0, copy.deepcopy(src_c.find(qn("p:bg"))))
    tree = dst_c.find(qn("p:spTree"))
    for el in list(tree):
        if el.tag in (qn("p:sp"), qn("p:pic"), qn("p:graphicFrame"), qn("p:cxnSp")):
            tree.remove(el)
    for el in frame:
        tree.append(copy.deepcopy(el))
    sh = list(s.shapes)
    set_runs(sh[0], TITLES[n][0])
    set_runs(sh[1], TITLES[n][1])
    set_runs(sh[-1], str(n))
    return s


def set_runs(shape, new_text):
    """Replace a v2 text shape's words, keeping its first run's formatting."""
    p = shape.text_frame.paragraphs[0]
    runs = p.runs
    runs[0].text = new_text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


S = {1: old[0]}
for n in range(2, len(TITLES) + 1):
    S[n] = new_slide(n)
ids = prs.slides._sldIdLst
for sl in old[1:]:  # drop v2's slides 2 to 7
    for sid in list(ids):
        if prs.part.related_part(sid.rId) is sl.part:
            prs.part.drop_rel(sid.rId)
            ids.remove(sid)

# ---- 1 title
s = S[1]
sh = {x.name: x for x in s.shapes}
set_runs(sh["Text 1"], TITLES[1][0])
sh["Text 1"].top = Inches(2.35)
sh["Text 1"].height = Inches(1.3)
set_runs(sh["Text 2"], TITLES[1][1])
set_runs(sh["Text 3"], "Nalin Rajput, Muttaqi Ahmad Alladin, Sai Dhanush Bharata")

# ---- 2 the picture
s = S[2]
Y = 2.2
x = papers(s, LEFT, Y, [INK] * 10, words="", gap=0.1, w=0.5, h=0.66)
text(s, LEFT, Y + 0.78, 5.9, 0.6, [[("10 samples", {"bold": True})], "ten papers, one try each"],
     size=15, line=20)
arrow(s, x + 0.2, Y + 0.15)
jx = x + 1.0
rect(s, jx, Y - 0.12, 2.3, 0.9, fill=WHITE, border=GOLD, width=2.0)
text(s, jx, Y - 0.12, 2.3, 0.9, [[("Judge", {"bold": True, "size": 20})], "scores each answer"],
     size=14, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line=22)
text(s, jx, Y + 0.9, 2.3, 0.6, [[("the teacher", {"bold": True})], "from 0 to 100"], size=15, line=20,
     align=PP_ALIGN.CENTER)
arrow(s, jx + 2.5, Y + 0.15)
kx = jx + 3.35
paper(s, kx, Y - 0.07, "91", fill=GOLD, w=0.62, h=0.8, size=16)
text(s, kx + 0.8, Y - 0.02, 2.2, 0.7, [[("Keep the", {"bold": True})], [("top score", {"bold": True})]],
     size=16, line=21)
DEFS = [("Sample", "one paper: one answer the model gave"),
        ("Judge", "a second model that scores answers. The paper calls it the verifier"),
        ("Best-of-N", "take N samples, keep the one the judge scores highest")]
y = 4.25
for k, v in DEFS:
    bar(s, LEFT + 0.02, y, 0.4)
    text(s, LEFT + 0.26, y, WIDE - 0.3, 0.4, [[(k + ":  ", {"bold": True, "color": GOLD}), (v, {})]],
         size=20, line=28, anchor=MSO_ANCHOR.MIDDLE)
    y += 0.66

# ---- 3 ask again and average
s = S[3]
Y = 2.25
text(s, LEFT, 1.98, 8, 0.3, "One answer, scored three times", size=16, color=GREY)
x = LEFT
for i, v in enumerate(("90", "70", "80")):
    c = rect(s, x, Y + 0.3, 1.0, 1.0, fill=INK, border=None, shape=MSO_SHAPE.OVAL)
    label(c, v, size=26)
    text(s, x - 0.2, Y + 1.4, 1.4, 0.3, f"call {i + 1}", size=15, color=GREY, align=PP_ALIGN.CENTER)
    x += 1.35
arrow(s, x + 0.1, Y + 0.6, w=0.8)
c = rect(s, x + 1.25, Y + 0.3, 1.0, 1.0, fill=GOLD, border=None, shape=MSO_SHAPE.OVAL)
label(c, "80", size=26)
text(s, x + 1.05, Y + 1.4, 1.4, 0.3, "average", size=15, color=GOLD, bold=True, align=PP_ALIGN.CENTER)
text(s, x + 2.9, Y + 0.3, 4.6, 1.2,
     [[("Call", {"bold": True, "color": GOLD}), (": asking the judge once to score one answer", {})],
      [("A made-up example, not a result", {"size": 14, "color": GREY, "italic": True})]],
     size=20, line=28)
question(s, 4.75, "Our question: does asking the judge more often always help?", size=26, h=0.6)

# ---- 4 the tie
s = S[4]
text(s, LEFT, 1.98, WIDE, 0.4, "Ten papers. The judge scores each different answer once, and gives both answers 90.",
     size=18)
Y = 2.6
xe = papers(s, LEFT, Y, [INK] * 9 + [GOLD], extra_gap_before=(9,))
text(s, LEFT, Y + 0.92, 6.8, 0.35, "9 papers give the right answer", size=16, bold=True)
text(s, xe - 0.62, Y + 0.92, 3.6, 0.35, "1 gives a wrong answer", size=16, bold=True, color=GOLD)
text(s, LEFT, 4.35, WIDE, 0.4, "Put the ten papers in a hat and draw one", size=18, color=GREY)
text(s, LEFT, 4.75, WIDE, 1.0, [[("Right 9 times in 10", {})]], size=54, italic=True, color=INK, line=64)

# ---- 5 the hidden vote
s = S[5]
CW, CH, CY = 5.64, 2.75, 1.98
card(s, LEFT, CY, CW, CH, "Draw a slip: one slip for each different answer", "Right 5 times in 10",
     "Two answers, two slips. The copies do not count.",
     pic=lambda x, y: papers(s, x, y, [INK, GOLD], w=0.5, h=0.66, size=13))
card(s, LEFT + CW + 0.27, CY, CW, CH, "Draw a paper: every copy is a ticket", "Right 9 times in 10",
     "Same answers, same scores, same judge. The copies vote.", gold=True,
     pic=lambda x, y: papers(s, x, y, [INK] * 9 + [GOLD], w=0.4, h=0.66, gap=0.08, size=11))
question(s, 5.1, [[("Majority vote", {"bold": True, "italic": False}),
                   (": forget the judge and keep the answer that the most papers agree on", {"italic": False, "color": INK})]],
         size=20, h=0.5)

# ---- 6 asking again
s = S[6]
CH = 2.8
card(s, LEFT, CY, CW, CH, "One call: both answers score 90, a tie", "Right 9 in 10: 90%",
     "We draw a paper. Nine of the ten are right.",
     pic=lambda x, y: papers(s, x, y, [INK] * 9 + [GOLD], w=0.4, h=0.66, gap=0.08, size=11))
card(s, LEFT + CW + 0.27, CY, CW, CH, "Ask again: 88 against 91, the tie is broken", "A judge right 4 in 5: 80%",
     "Each answer now has one chance, however many copies it has. Made-up numbers.", gold=True,
     pic=lambda x, y: (paper(s, x, y, "88", fill=INK, w=0.5, h=0.66, size=13),
                       paper(s, x + 0.64, y, "91", fill=GOLD, w=0.5, h=0.66, size=13)))
question(s, 5.15, "To do better than the tie, the judge must be right more than 9 times in 10", size=24, h=0.6)

# ---- 7 the theorem as an example
s = S[7]
text(s, LEFT, 1.98, WIDE, 0.4,
     "A worked example: ten papers, three answers, and a judge whose scores carry no information", size=18)
Y = 2.55
x = papers(s, LEFT, Y, [INK] * 6, words="", w=0.5, h=0.66, gap=0.1)
text(s, LEFT, Y + 0.76, 3.6, 0.3, "6 papers: the right answer", size=15, bold=True)
x2 = papers(s, x + 0.45, Y, [GOLD] * 2, words="", w=0.5, h=0.66, gap=0.1)
text(s, x + 0.45, Y + 0.76, 1.6, 0.3, "2: wrong", size=15, bold=True, color=GOLD)
papers(s, x2 + 0.45, Y, [SAND] * 2, words="", w=0.5, h=0.66, gap=0.1)
text(s, x2 + 0.45, Y + 0.76, 2.2, 0.3, "2: another wrong", size=15, bold=True, color=GREY)
CW3 = 3.6
for k, (big, head, how, colr) in enumerate([
        ("60%", "All three answers tie", "6 of 10 papers are right", INK),
        ("50%", "Two answers tie", "the average of 75%, 75% and 0%", INK),
        ("33%", "One answer wins alone", "1 answer in 3 is right", GOLD)]):
    xx = LEFT + k * (CW3 + 0.375)
    text(s, xx, 3.8, CW3, 0.9, big, size=54, italic=True, color=colr, line=62)
    text(s, xx, 4.72, CW3, 0.3, head, size=18, bold=True)
    text(s, xx, 5.06, CW3, 0.3, how, size=15, color=GREY)
    if k:
        arrow(s, xx - 0.95, 4.05, w=0.6, h=0.36)
question(s, 5.65, [[("If the right answer were on only 2 papers: 20%, 25%, 33%. ", {"italic": False, "color": INK}),
                    ("Then a smaller tie would help.", {"italic": False, "color": INK, "bold": True})]],
         size=18, h=0.45)

# ---- 8 the experiment
s = S[8]
CW4 = 2.7
for k, (big, head, sub) in enumerate([
        ("900", "math problems", "from the MATH collection"),
        ("64", "answers to each", "all written by GPT Luna"),
        ("417", "problems we score", "the pile has right and wrong answers"),
        ("4 × 5", "judges × calls", "each judge scores each answer five times")]):
    xx = LEFT + k * (CW4 + 0.25)
    text(s, xx, 1.95, CW4, 1.0, big, size=60, italic=True, color=GOLD if k == 2 else INK, line=70)
    text(s, xx, 3.0, CW4, 0.3, head, size=18, bold=True)
    text(s, xx, 3.36, CW4, 0.6, sub, size=14, color=GREY, line=19)
bullets(s, [([("Quick judges: ", {"bold": True}), ("GPT Luna and GPT Terra. ", {}),
              ("Thinking judges: ", {"bold": True}), ("Terra thinking and Sol thinking.", {})], 1),
            ("The judge sees only the final answer. The answers never change: we compare one call with five.", 1)],
        size=18, start=4.5, gap=0.22)

# ---- 9 the hidden vote, measured
s = S[9]
FR = (LEFT - 0.1, 1.9, 8.3, 4.6)
columns(s, *FR, JUDGES7,
        [("MATH, 417 problems", VOTE[:4] + [None] * 3, INK), ("Multiplication, 66 problems", [None] * 4 + VOTE[4:], GOLD)],
        0, 20, 5, "Points the hidden vote adds, one call", fmt='0.0', axis_fmt='0', overlap=100, gap=45,
        box=(0.10, 0.13, 0.88, 0.68), cat_size=12)
panel(s, 9.35, [(1.98, "How we measured it", INK, "Same scores, two ways to break a tie: draw a paper, or draw a slip. The gap is the vote."),
                (3.6, "Biggest on MATH", INK, "GPT Luna: the vote adds 9.7 points."),
                (4.75, "All seven are clear", GOLD, "Every 95% interval stays above zero.")], w=3.1)

# ---- 10 why ties are common
s = S[10]
FR = (LEFT - 0.1, 1.9, 7.6, 4.6)
columns(s, *FR, [r[0] for r in MATH],
        [("One judge call", [r[5] for r in MATH], INK), ("Five judge calls", [r[6] for r in MATH], SAND)],
        0, 100, 25, "Problems where the top score is tied", fmt='0"%"')
PX = 8.75
bar(s, PX - 0.2, 1.98, 4.3, color=RULE, width=1.0)
text(s, PX, 1.9, 3.7, 0.9, "86 to 100%", size=44, italic=True, color=GOLD, line=52)
text(s, PX, 2.75, 3.7, 0.8, "of the scores from the GPT and Gemini judges are exactly 0 or exactly 100",
     size=15, color=INK, line=20)
text(s, PX, 3.95, 3.7, 0.3, "Five calls break many ties", size=16, bold=True)
text(s, PX, 4.29, 3.7, 0.8, "GPT Luna: 83% of problems tied with one call, 41% with five.", size=14, color=GREY, line=19)
text(s, PX, 5.3, 3.7, 0.8, "Same 417 MATH problems. A tie here means different answers share the top score.",
     size=13, color=GREY, italic=True, line=18)

# ---- 11 the weakest judge
s = S[11]
FR = (LEFT - 0.1, 1.9, 7.6, 4.6)
BOX = (0.12, 0.08, 0.85, 0.74)
columns(s, *FR, ["Luna, one call", "Luna, five calls", "One random paper", "Majority vote"],
        [("Right answers", [34.20, 30.72, RANDOM, PLURALITY], INK)], 0, 50, 10, "Problems answered right",
        fmt='0"%"', legend=False, point_colors=[INK, GOLD, SAND, SAND], gap=60, box=BOX)
PX = 8.75
bar(s, PX - 0.2, 1.98, 4.3, color=RULE, width=1.0)
text(s, PX, 1.9, 3.7, 1.0, [[(MINUS + "3.5", {}), ("  points", {"size": 20, "italic": False, "color": GREY})]],
     size=60, italic=True, color=GOLD, line=70)
text(s, PX, 3.0, 3.7, 0.6, "GPT Luna with five calls instead of one", size=16, bold=True, line=21)
text(s, PX, 3.65, 3.7, 0.5, "95% interval: " + MINUS + "6.3 to " + MINUS + "0.7", size=14, color=GREY, line=19)
text(s, PX, 4.3, 3.7, 0.3, "Using no judge does better", size=16, bold=True)
text(s, PX, 4.64, 3.7, 0.6, "A random paper and a majority vote both beat Luna.", size=14, color=GREY, line=19)
text(s, PX, 5.5, 3.7, 0.8, "Luna also wrote these answers, so it grades its own work.",
     size=13, color=GREY, italic=True, line=18)

# ---- 12 shuffled scores
s = S[12]
COL = 5.2
for k, (x, big, colr, who, sub) in enumerate([
        (LEFT, MINUS + "4.65", INK, "Scores handed out at random",
         "What five calls would cost a judge that knows nothing"),
        (LEFT + COL + 0.55, MINUS + "3.49", GOLD, "GPT Luna's real scores",
         "What five calls did cost, on the same 417 problems")]):
    text(s, x, 1.95, COL, 1.1, [[(big, {}), ("  points", {"size": 22, "italic": False, "color": GREY})]],
         size=68, color=colr, italic=True, line=78)
    text(s, x, 3.1, COL, 0.35, who, size=18, bold=True)
    text(s, x, 3.5, COL, 0.35, sub, size=15, color=GREY)
bar(s, LEFT + COL + 0.27, 2.0, 1.85, color=RULE, width=1.0)
question(s, 4.5, "The two are not clearly different", size=24, h=0.55)
text(s, LEFT + 0.26, 5.2, WIDE - 0.3, 0.6,
     "For this judge, extra calls break ties, the vote goes, and nothing better takes its place.",
     size=18, color=INK, line=24)

# ---- 13 the better judges
s = S[13]
FR = (LEFT - 0.1, 1.9, 7.9, 4.6)
BOX = (0.12, 0.13, 0.85, 0.70)
columns(s, *FR, [r[0] for r in MATH],
        [("One judge call", [r[7] for r in MATH], INK), ("Five judge calls", [r[8] for r in MATH], SAND)],
        0, 100, 25, "Problems answered right", fmt='0"%"', box=BOX)
level_line(s, FR, BOX, PLURALITY, 0, 100, "Majority vote, 43.9%", left=True)
PX = 9.05
bar(s, PX - 0.2, 1.98, 4.3, color=RULE, width=1.0)
text(s, PX, 1.98, 3.4, 0.3, "Change with five calls", size=16, bold=True)
y = 2.45
for who, v in (("GPT Luna", -3.49), ("GPT Terra", 7.33), ("Terra thinking", 4.72), ("Sol thinking", 2.77)):
    sgn = MINUS if v < 0 else "+"
    text(s, PX, y, 1.35, 0.5, f"{sgn}{abs(v):.1f}", size=28, italic=True, color=GOLD if v < 0 else INK, line=34)
    text(s, PX + 1.4, y + 0.1, 2.0, 0.3, who, size=15, color=GREY)
    y += 0.62
text(s, PX, 5.2, 3.4, 1.0, "Above the line with one call: gains. Below the line: loses. Points of accuracy, 417 MATH problems.",
     size=13, color=GREY, italic=True, line=18)

# ---- 14 by rank of the right answer
s = S[14]
FR = (LEFT - 0.1, 1.9, 8.3, 4.6)
cats = ["Right answer is the most popular (184 problems)", "In between (159 problems)",
        "Right answer is the least popular (74 problems)"]
columns(s, *FR, cats, [(j, list(v), c) for (j, v), c in zip(BY_RANK.items(), (INK, GOLD, SAND, GREY))],
        -15, 10, 5, "Change in the vote's help, in points",
        fmt='+0.0;' + MINUS + '0.0;0.0', axis_fmt='+0;' + MINUS + '0;0', gap=40, overlap=-5, box=(0.10, 0.13, 0.88, 0.66), cat_size=12, label_size=11)
panel(s, 9.35, [(1.98, "Popular right answers lose", GOLD, "The vote's help fell for all four judges. GPT Luna: " + MINUS + "13.3 points."),
                (3.3, "Rare right answers gain", INK, "The vote's help rose for all four judges. GPT Luna: +6.3 points."),
                (4.62, "In between", INK, "No clear change for any judge.")], w=3.1,
      note="Change in the vote, not in accuracy. The eight end intervals exclude zero.", note_y=5.65)

# ---- 15 skill alone does not decide
s = S[15]
cd = XyChartData()
for lab, rows in (("MATH", MATH), ("Multiplication", MUL)):
    ser = cd.add_series(lab)
    for r in rows:
        ser.add_data_point(r[1], r[2])
gf = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, Inches(LEFT - 0.1), Inches(1.9), Inches(7.9), Inches(4.6), cd)
ch = gf.chart
ch.font.name = FONT
ch.has_title = False
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.TOP
ch.legend.include_in_layout = False
chart_font(ch.legend, 13, INK)
xa, ya = ch.category_axis, ch.value_axis
xa.minimum_scale, xa.maximum_scale, xa.major_unit = 0.4, 1.0, 0.1
ya.minimum_scale, ya.maximum_scale, ya.major_unit = -20, 40, 10
soften(xa, False)
soften(ya, True)
xa.tick_label_position = XL_TICK_LABEL_POSITION.LOW
xa.tick_labels.number_format, xa.tick_labels.number_format_is_linked = '0%', False
ya.tick_labels.number_format, ya.tick_labels.number_format_is_linked = '+0;' + MINUS + '0;0', False
axis_title(xa, "Skill of the judge with one call (50% is a coin flip)")
axis_title(ya, "Points gained or lost with five calls")
POS = {"GPT Luna": XL_LABEL_POSITION.RIGHT, "GPT Terra": XL_LABEL_POSITION.RIGHT,
       "Terra thinking": XL_LABEL_POSITION.ABOVE, "Sol thinking": XL_LABEL_POSITION.RIGHT,
       "Gemini": XL_LABEL_POSITION.RIGHT, "Jev": XL_LABEL_POSITION.RIGHT}
for ser, rows, colr, hexc, mk in zip(ch.plots[0].series, (MATH, MUL), (INK, GOLD), ("1A1A1A", "8E6F3E"),
                                     (XL_MARKER_STYLE.CIRCLE, XL_MARKER_STYLE.DIAMOND)):
    ser.format.line.fill.background()
    ser.marker.style = mk
    ser.marker.size = 10
    ser.marker.format.fill.solid()
    ser.marker.format.fill.fore_color.rgb = colr
    ser.marker.format.line.color.rgb = colr
    for i, r in enumerate(rows):
        dl = ser.points[i].data_label
        dl.position = XL_LABEL_POSITION.LEFT if (rows is MATH and i == 0) else POS[r[0]]
        tf = dl.text_frame
        tf.text = r[0]
        set_font(tf.paragraphs[0].runs[0].font, size=12, color=colr, bold=True)
    err_bars(ser, [r[4] - r[2] for r in rows], [r[2] - r[3] for r in rows], hexc)
plot_box(ch, 0.11, 0.13, 0.70, 0.66)
panel(s, 9.05, [(1.98, "Same skill", INK, "Jev 69%, Gemini 68%."),
                (2.9, "Very different gains", GOLD, "Jev +0.15 points. Gemini +29.3 points."),
                (4.1, "A likely reason", INK, "Gemini's top score was tied on 90% of problems, Jev's on 35%.")],
      w=3.4, note="Skill: how often the judge scores a right answer above a wrong one, a tie counting as half. Bars are 95% intervals.", note_y=5.3)

# ---- 16 the count rule
s = S[16]
text(s, LEFT, 1.98, WIDE, 0.4,
     [[("Count rule", {"bold": True, "color": GOLD}), (": when answers tie at the top, take the tied answer that the most papers gave", {})]],
     size=20)
CH = 2.8
CY2 = 2.6
card(s, LEFT, CY2, CW, CH, "Draw a paper from the tie", "Right 9 times in 10",
     "One time in ten we draw the wrong paper.",
     pic=lambda x, y: papers(s, x, y, [INK] * 9 + [GOLD], w=0.4, h=0.66, gap=0.08, size=11))
card(s, LEFT + CW + 0.27, CY2, CW, CH, "Count rule: nine papers against one", "Right every time",
     "In this example. If the popular tied answer is wrong, the count rule picks wrong.", gold=True,
     pic=lambda x, y: papers(s, x, y, [INK] * 9 + [GOLD], w=0.4, h=0.66, gap=0.08, size=11))
question(s, 5.7, "It costs no extra calls to the judge", size=24, h=0.55)

# ---- 17 the count rule on data
s = S[17]
FR = (LEFT - 0.1, 1.9, 8.3, 4.6)
columns(s, *FR, JUDGES7,
        [("MATH, 417 problems", COUNT_GAIN[:4] + [None] * 3, INK),
         ("Multiplication, 66 problems", [None] * 4 + COUNT_GAIN[4:], GOLD)],
        0, 16, 4, "Points gained by the count rule, one call", fmt='+0.0', axis_fmt='0', overlap=100, gap=45,
        box=(0.10, 0.13, 0.88, 0.68), cat_size=12)
panel(s, 9.35, [(1.98, "GPT Luna on MATH", INK, "34.2% right becomes 37.9%."),
                (2.95, "Gemini on multiplication", GOLD, "46.5% right becomes 60.6%, with no extra call."),
                (4.2, "Thinking judges", INK, "They rarely tie, so the gain is small. For Sol the 95% interval includes zero.")],
      w=3.1, note="Compared with drawing a paper, same scores.", note_y=5.75)

# ---- 18 no rescue
s = S[18]
FR = (LEFT - 0.1, 1.9, 7.6, 4.6)
BOX = (0.12, 0.08, 0.85, 0.70)
columns(s, *FR, ["Draw a paper, one call", "Draw a paper, five calls", "Count rule, one call", "Count rule, five calls"],
        [("Right answers", [34.20, 30.72, 37.87, 31.89], INK)], 0, 50, 10, "Problems GPT Luna answers right",
        fmt='0"%"', legend=False, point_colors=[INK, SAND, INK, GOLD], gap=60, box=BOX, cat_size=12)
level_line(s, FR, BOX, PLURALITY, 0, 50, "Majority vote, 43.9%")
PX = 8.75
bar(s, PX - 0.2, 1.98, 4.3, color=RULE, width=1.0)
text(s, PX, 1.9, 3.7, 1.0, [[(MINUS + "6.0", {}), ("  points", {"size": 20, "italic": False, "color": GREY})]],
     size=60, italic=True, color=GOLD, line=70)
text(s, PX, 3.0, 3.7, 0.6, "GPT Luna with the count rule, five calls instead of one", size=16, bold=True, line=21)
text(s, PX, 3.95, 3.7, 0.3, "Why", size=16, bold=True)
text(s, PX, 4.29, 3.7, 0.9, "The count rule acts only in a tie. Five calls break many ties.", size=14, color=GREY, line=19)
text(s, PX, 5.3, 3.7, 0.8, "A better way to break ties. Not a cure for a judge that cannot tell right from wrong.",
     size=13, color=GREY, italic=True, line=18)

# ---- 19 the check
s = S[19]
BW = 3.3
rect(s, LEFT, 2.5, BW, 1.5, border=RULE)
hline(s, LEFT, 2.52, BW)
text(s, LEFT + 0.2, 2.5, BW - 0.4, 1.5, [[("100 problems", {"bold": True, "size": 22})], "with known answers"],
     size=16, anchor=MSO_ANCHOR.MIDDLE, line=26)
arrow(s, LEFT + BW + 0.12, 3.07)
QX = LEFT + BW + 0.85
rect(s, QX, 2.5, 3.7, 1.5, border=GOLD, width=2.0)
text(s, QX + 0.2, 2.5, 3.3, 1.5,
     [[("Does the judge beat a majority vote?", {"bold": True, "size": 20})], "one call, with the count rule"],
     size=15, anchor=MSO_ANCHOR.MIDDLE, line=25)
AX = QX + 3.7 + 0.12
arrow(s, AX, 2.45)
arrow(s, AX, 3.75)
OX = AX + 0.73
text(s, AX - 0.05, 2.1, 0.7, 0.3, "Yes", size=15, bold=True, color=INK, align=PP_ALIGN.CENTER)
text(s, AX - 0.05, 4.15, 0.7, 0.3, "No", size=15, bold=True, color=GOLD, align=PP_ALIGN.CENTER)
OW = LEFT + WIDE - OX
r = rect(s, OX, 2.1, OW, 1.05, fill=INK, border=None)
label(r, "Use the judge, with five calls", size=17)
r = rect(s, OX, 3.4, OW, 1.05, fill=GOLD, border=None)
label(r, "Drop the judge, use the majority vote", size=17)
question(s, 5.2, "Check on a small pile of papers before paying for five rounds of grading", size=22, h=0.55)

# ---- 20 the check on our data
s = S[20]
CW4, CH4 = 2.7, 2.9
for k, (who, big, verdict, sub, gold) in enumerate([
        ("GPT Luna", "43.7%", "Rejected, 98% of splits",
         "Majority vote: 43.9%. Five calls, no check: 30.7%.", True),
        ("GPT Terra", "61.3%", "Kept every time", "Five calls with the count rule.", False),
        ("Terra thinking", "99.5%", "Kept every time", "Five calls with the count rule.", False),
        ("Sol thinking", "99.3%", "Kept every time", "Five calls with the count rule.", False)]):
    xx = LEFT + k * (CW4 + 0.25)
    rect(s, xx, 1.98, CW4, CH4, border=GOLD if gold else RULE, width=2.0 if gold else 1.0)
    if not gold:
        hline(s, xx, 2.0, CW4)
    text(s, xx + 0.2, 2.15, CW4 - 0.4, 0.3, who, size=16, color=GOLD if gold else GREY, bold=gold)
    text(s, xx + 0.2, 2.5, CW4 - 0.4, 0.8, big, size=44, italic=True, color=INK, line=52)
    text(s, xx + 0.2, 3.35, CW4 - 0.4, 0.5, verdict, size=15, bold=True, line=19)
    text(s, xx + 0.2, 4.03, CW4 - 0.4, 0.8, sub, size=13, color=GREY, line=17)
bullets(s, [("Check on 100 problems, score on the other 317, repeated over 2,000 random splits.", 1),
            ("Same 417 problems, designed after seeing the results: a check of the recipe, not a test on new data.", 1)],
        size=17, start=5.15, gap=0.2)

# ---- 21 what we did not show
s = S[21]
bullets(s, [([("One clear loss. ", {"bold": True}), ("One weak judge, which also graded its own answers.", {})], 1),
            ([("It needs a big pile. ", {"bold": True}),
              ("No loss at 8 samples (+0.2). At 64 samples, " + MINUS + "3.5, borderline after correcting for 20 comparisons (p = 0.076).", {})], 2),
            ([("Smaller over all 900 problems. ", {"bold": True}), (MINUS + "1.6 points for Luna, +3.4 for Terra.", {})], 1),
            ([("A narrow setting. ", {"bold": True}),
              ("Short answers, the judge sees only the final answer, one answer-writer per task, closed models.", {})], 2),
            ([("Ranks better, picks worse: ", {"bold": True}), ("proved for two answers, not seen clearly in real data.", {})], 1)],
        size=18, gap=0.2)

# ---- 22 what to do
s = S[22]
bullets(s, [("Write down how often the top score is tied, and how you break ties.", 1),
            ("When scores tie, use the count rule. It costs no extra calls.", 1),
            ("On about 100 problems with known answers, check that one call beats a majority vote.", 2),
            ("If it does, spend the extra calls. If it does not, use the majority vote.", 1)],
        size=20, numbered=True, gap=0.3)

# ---- 23 what to remember
s = S[23]
y = 1.98
for k, (words, colr) in enumerate([("A tie is a vote.", INK),
                                   ("Asking the judge again breaks ties, and takes that vote away.", INK),
                                   ("Extra calls pay only if the judge is better than the vote.", GOLD)]):
    bar(s, LEFT + 0.02, y, 0.6)
    text(s, LEFT + 0.26, y, WIDE - 0.3, 0.6, words, size=28, italic=True, color=colr, line=36,
         anchor=MSO_ANCHOR.MIDDLE)
    y += 0.9
papers(s, LEFT + 0.26, 4.85, [INK] * 9 + [GOLD], w=0.4, h=0.54, gap=0.08, size=11, extra_gap_before=(9,))
text(s, LEFT + 5.6, 4.85, 6.0, 0.54, "Is this judge right more than 9 times in 10?", size=18, color=GREY,
     anchor=MSO_ANCHOR.MIDDLE)
text(s, LEFT, 5.95, WIDE, 0.35, "Thank you. Questions?", size=20, color=GOLD, italic=True)

# ---------------------------------------------------------------- notes, order, save
for n, s in S.items():
    s.notes_slide.notes_text_frame.text = "\n".join(SCRIPT[n]["paras"])

out = HERE / "578ppt_v4.pptx"
prs.save(out)
words = sum(len(" ".join(SCRIPT[n]["paras"]).split()) for n in SCRIPT)
print(f"saved {out}: {len(prs.slides)} slides, {words} spoken words in the notes")
