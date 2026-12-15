"""Build slides/talk/578ppt_v3.pptx from 578ppt_v2.pptx (v2 is read, never written).

    python slides/talk/make_v3.py

Keeps v2's master, fonts, colours, header, footer and page numbers. Every number on the slides
is from results/kaxis/judge_map.json; see VIDEO_SCRIPT.md for the table.
Prints each shape's box as fractions of the slide, for the highlighter cues in VIDEO_SCRIPT.md.
"""
import copy
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import (XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION,
                             XL_MARKER_STYLE, XL_TICK_LABEL_POSITION, XL_TICK_MARK)
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).parent
FONT = "Libre Franklin"
INK, GOLD, SAND, GREY, RULE, WHITE = (RGBColor.from_string(c) for c in
                                      ("1A1A1A", "8E6F3E", "CFB991", "55555A", "DEDBD4", "FFFFFF"))
LEFT = 0.889  # inches, v2's left margin

# ---------------------------------------------------------------- numbers (judge_map.json)
MATH = [  # judge, AUROC one call, change one -> five, CI low, CI high, top tie one, top tie five
    ("GPT Luna", 0.520, -3.49, -6.32, -0.66, 83.3, 40.8),
    ("GPT Terra", 0.741, 7.33, 4.63, 10.13, 58.1, 20.1),
    ("Terra, thinking", 0.965, 4.72, 3.55, 5.94, 13.5, 3.8),
    ("Sol, thinking", 0.980, 2.77, 1.95, 3.66, 8.7, 3.8),
]
MUL = [
    ("Gemini", 0.683, 29.29, 22.07, 36.27),
    ("GPT Luna", 0.546, -4.52, -11.30, 2.78),
    ("Jev", 0.691, 0.15, -4.23, 4.69),
]

NOTES = {
    1: "Many AI systems check their own answers with a second model, a judge. A common belief is "
       "that asking the judge more times can only help. We asked if that is always true. It is "
       "not. I'm Nalin, and this is work with Muttaqi and Sai Dhanush.",
    2: "First, what is Best-of-N? We ask a model the same question N times. A judge scores every "
       "answer from 0 to 100, and we keep the top score. Here the right answer appears twice with "
       "82, but a near miss gets 91, so the wrong answer wins. So a judge can be wrong. The "
       "natural fix is to ask it again and average the scores. Our question is whether that fix "
       "always works.",
    3: "Here is why it may not. Take ten samples of one question. Nine give the right answer and "
       "one gives a wrong answer. The judge scores both answers 90. That is a tie. If we break it "
       "by drawing one of the ten tied samples, we are right nine times in ten. So the tie is a "
       "hidden majority vote. Now ask the judge again until one answer wins. Each answer gets one "
       "chance, and the vote is gone. The judge must now pick right more than nine times in ten "
       "to do better.",
    4: "We tested this on 417 problems from the MATH benchmark, with 64 answers to each. We kept "
       "the answers fixed and compared one judge call with five. With GPT Luna as the judge, "
       "accuracy fell by three and a half points, from 34.2 percent to 30.7. With GPT Terra, a "
       "better judge, the same five calls added 7.3 points. To be honest about it: Luna is close "
       "to guessing here. It puts a right answer above a wrong one 52 percent of the time, and a "
       "coin flip gets 50. A plain majority vote, with no judge, gets 43.9 percent.",
    5: "Here are all our full judge tests on one chart. Left to right is how well the judge ranks "
       "answers. Up and down is what five calls did to accuracy. On the left, the judge that is "
       "close to guessing loses. In the middle, decent judges gain the most. They have many ties "
       "to break and the skill to break them. On the right, judges that think a little are almost "
       "perfect. They rarely tie, so they gain only a few points. One judge, Jev, ranks decently "
       "and gains nothing. So ranking skill alone does not decide it.",
    6: "So why does asking more hurt a weak judge? More calls break ties. With one call, Luna's "
       "top score was tied on 83 percent of problems. With five calls, 41 percent. Every broken "
       "tie removes some of the hidden vote. For Luna the vote added 9.7 points with one call and "
       "5.1 with five. A judge close to guessing cannot make up what the vote gave. A good judge "
       "can.",
    7: "What can we not claim? The loss we measured is for a judge close to guessing, and that "
       "judge rated its own answers. We proved that a judge can rank better and still pick worse, "
       "but only in a model with two answers. We have not seen that clearly in real data.",
    8: "So what should you do? One. Record how often your top score is tied, and how you break "
       "ties. Two. On a small labelled set, compare one judge call with a majority vote. Three. "
       "If the judge does not beat the vote, use the vote. Four. If it does, spend the extra "
       "calls on the tied answers. More checking pays only if the judge beats the vote it "
       "destroys. Thank you.",
}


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


def bar(slide, x, y, h, color=SAND, width=3.0, name=None):
    """v2's vertical accent rule."""
    c = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x), Inches(y + h))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    if name:
        c.name = name
    return c


def hline(slide, x, y, w, color=RULE, width=3.0):
    c = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x + w), Inches(y))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    return c


def set_runs(shape, new_text):
    """Replace a v2 text shape's words, keeping its first run's formatting."""
    p = shape.text_frame.paragraphs[0]
    runs = p.runs
    runs[0].text = new_text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def strip(slide, keep_names):
    """Remove every shape whose name is not in keep_names (and drop picture relationships)."""
    for sh in list(slide.shapes):
        if sh.name in keep_names:
            continue
        blip = sh._element.find(".//" + qn("a:blip"))
        if blip is not None:
            slide.part.drop_rel(blip.get(qn("r:embed")))
        sh._element.getparent().remove(sh._element)


def frame_names(slide):
    """Title, subtitle and the four footer shapes: the first two and the last four shapes."""
    names = [s.name for s in slide.shapes]
    return set(names[:2] + names[-4:])


def notes(slide, words):
    slide.notes_slide.notes_text_frame.text = words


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
    ser = series._element
    ser.find(qn("c:xVal")).addprevious(etree.fromstring(xml))


def plot_box(chart, x, y, w, h):
    """Fix the inner plot area as fractions of the chart frame, so labels have room and the
    highlighter boxes in VIDEO_SCRIPT.md can be computed."""
    C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
    pa = chart._chartSpace.find(".//" + qn("c:plotArea"))
    old = pa.find(qn("c:layout"))
    if old is not None:
        pa.remove(old)
    xml = (f'<c:layout xmlns:c="{C}"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/>'
           f'<c:yMode val="edge"/><c:x val="{x}"/><c:y val="{y}"/><c:w val="{w}"/><c:h val="{h}"/>'
           f'</c:manualLayout></c:layout>')
    pa.insert(0, etree.fromstring(xml))


# ---------------------------------------------------------------- build
prs = Presentation(HERE / "578ppt_v2.pptx")
S = list(prs.slides)

# an eighth slide: a copy of v2's last slide (title, subtitle, bullets, footer; no pictures)
new = prs.slides.add_slide(S[6].slide_layout)
src_c, dst_c = S[6]._element.find(qn("p:cSld")), new._element.find(qn("p:cSld"))
if src_c.find(qn("p:bg")) is not None and dst_c.find(qn("p:bg")) is None:
    dst_c.insert(0, copy.deepcopy(src_c.find(qn("p:bg"))))
src_t, dst_t = src_c.find(qn("p:spTree")), dst_c.find(qn("p:spTree"))
for el in list(dst_t):
    if el.tag in (qn("p:sp"), qn("p:pic"), qn("p:graphicFrame"), qn("p:cxnSp")):
        dst_t.remove(el)
for el in src_t:
    if el.tag in (qn("p:sp"), qn("p:cxnSp")):
        dst_t.append(copy.deepcopy(el))
ids = prs.slides._sldIdLst
ids.insert(6, ids[-1])  # the copy becomes slide 7, v2's last slide becomes slide 8
S = list(prs.slides)

# ---- 1 title
s = S[0]
sh = {x.name: x for x in s.shapes}
set_runs(sh["Text 1"], "Does Asking the Judge Again Always Help?")
sh["Text 1"].top = Inches(1.75)
sh["Text 1"].height = Inches(1.9)
set_runs(sh["Text 2"], "Best-of-N, tied scores and a hidden majority vote")

# ---- 2 what is Best-of-N
s = S[1]
sh = {x.name: x for x in s.shapes}
set_runs(sh["Text 0"], "What is Best-of-N?")
set_runs(sh["Text 35"], "The judge can be wrong. The natural fix is to ask it again and average the scores.")
sh["Text 35"].height = Inches(0.4)
for r in sh["Text 35"].text_frame.paragraphs[0].runs:
    r.font.size = Pt(18)
bar(s, LEFT + 0.02, 5.05, 0.5, name="Question bar")
text(s, LEFT + 0.26, 5.05, 11.0, 0.5, "Our question: does asking the judge more times always help?",
     size=24, color=GOLD, italic=True, line=30, name="Question")

# ---- 3 the tie picture
s = S[2]
strip(s, frame_names(s))
sh = list(s.shapes)
set_runs(sh[0], "What if two answers get the same score?")
set_runs(sh[1], "A tie between answers is a hidden majority vote")
text(s, LEFT, 1.98, 11.5, 0.4, "Ten samples of one question. The judge gives every one a score of 90.",
     size=18, name="Setup line")
D, GAP, Y0 = 0.66, 0.16, 2.5
for i in range(10):
    x = LEFT + i * (D + GAP) + (0.45 if i == 9 else 0)
    c = rect(s, x, Y0, D, D, fill=INK if i < 9 else GOLD, border=None, shape=MSO_SHAPE.OVAL,
             name=f"Sample {i + 1}")
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "90"
    set_font(r.font, size=16, color=WHITE, bold=True)
x10 = LEFT + 9 * (D + GAP) + 0.45
text(s, LEFT, Y0 + D + 0.1, 7.2, 0.35, "9 samples give the right answer", size=16, bold=True, name="Nine label")
text(s, x10, Y0 + D + 0.1, 3.6, 0.35, "1 gives a wrong answer", size=16, bold=True, color=GOLD, name="One label")
CW, CH, CY = 5.64, 1.95, 3.98
for k, (x, head, big, small, gold) in enumerate([
        (LEFT, "Ask the judge once: the tie stays", "Right 9 times in 10",
         "We draw one of the ten tied samples. Nine are right, so the copies vote.", False),
        (LEFT + CW + 0.27, "Ask again until one answer wins", "The judge must beat 9 in 10",
         "Each answer now gets one chance, however many copies it has. The vote is gone.", True)]):
    rect(s, x, CY, CW, CH, border=GOLD if gold else RULE, width=2.0 if gold else 1.0, name=f"Card {k + 1}")
    if not gold:
        hline(s, x, CY + 0.02, CW)
    text(s, x + 0.25, CY + 0.2, CW - 0.5, 0.3, head, size=16, color=GOLD if gold else GREY, bold=gold,
         name=f"Card {k + 1} head")
    text(s, x + 0.25, CY + 0.58, CW - 0.5, 0.5, big, size=26, bold=True, name=f"Card {k + 1} big")
    text(s, x + 0.25, CY + 1.16, CW - 0.5, 0.7, small, size=16, color=GREY, line=21, name=f"Card {k + 1} small")

# ---- 4 the MATH result
s = S[3]
strip(s, frame_names(s))
sh = list(s.shapes)
set_runs(sh[0], "Does asking five times help?")
set_runs(sh[1], "It depends on how good the judge is")
COL = 5.2
for k, (x, big, colr, who, nums) in enumerate([
        (LEFT, "−3.5", GOLD, "GPT Luna, a judge close to guessing",
         "34.2% right with one call, 30.7% with five"),
        (LEFT + COL + 0.55, "+7.3", INK, "GPT Terra, a decent judge",
         "53.1% right with one call, 60.4% with five")]):
    text(s, x, 1.92, COL, 1.1, [[(big, {}), ("  points", {"size": 22, "italic": False, "color": GREY})]],
         size=68, color=colr, italic=True, line=78, name=f"Big {k + 1}")
    text(s, x, 3.05, COL, 0.35, who, size=18, color=INK, name=f"Who {k + 1}")
    text(s, x, 3.42, COL, 0.35, nums, size=16, color=GREY, name=f"Numbers {k + 1}")
bar(s, LEFT + COL + 0.27, 2.0, 1.75, color=RULE, width=1.0, name="Divider")
bar(s, LEFT + 0.02, 4.25, 0.72, name="Honest bar")
text(s, LEFT + 0.26, 4.25, 11.2, 0.72,
     [[("The judge that lost is close to guessing. ", {"bold": True}),
       ("Luna puts a right answer above a wrong one 52% of the time. A coin flip gets 50%. "
        "A plain majority vote, with no judge, is right 43.9% of the time.", {})]],
     size=18, line=25, name="Honest note")
text(s, LEFT, 5.45, 11.5, 0.3,
     "417 MATH problems, the same 64 answers to each for every judge. Luna also wrote the answers. "
     "In the 52%, a tie counts as half.",
     size=14, color=GREY, italic=True, name="Footnote")

# ---- 5 every judge on one chart
s = S[4]
strip(s, frame_names(s))
sh = list(s.shapes)
set_runs(sh[0], "Which judges gain from more calls?")
set_runs(sh[1], "The judge close to guessing loses. Better judges gain.")
cd = XyChartData()
for label, rows in (("MATH", MATH), ("Multiplication", MUL)):
    ser = cd.add_series(label)
    for r in rows:
        ser.add_data_point(r[1], r[2])
gf = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, Inches(LEFT - 0.1), Inches(1.9), Inches(7.9), Inches(4.5), cd)
gf.name = "Judge chart"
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
xa.tick_labels.number_format, xa.tick_labels.number_format_is_linked = "0.0", False
ya.tick_labels.number_format, ya.tick_labels.number_format_is_linked = '+0;−0;0', False
axis_title(xa, "How well the judge ranks answers (0.5 is guessing, 1.0 is perfect)")
axis_title(ya, "Points gained or lost with five calls")
POS = {"GPT Luna": XL_LABEL_POSITION.RIGHT, "GPT Terra": XL_LABEL_POSITION.RIGHT,
       "Terra, thinking": XL_LABEL_POSITION.ABOVE, "Sol, thinking": XL_LABEL_POSITION.RIGHT,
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
PX = 9.05
bar(s, PX - 0.2, 1.98, 4.3, color=RULE, width=1.0, name="Panel rule")
for k, (y, head, colr, body) in enumerate([
        (1.98, "Close to guessing: loses", GOLD, "GPT Luna, −3.5 points on MATH."),
        (2.95, "Decent: gains most", INK, "Many ties to break, and the skill to break them. Terra +7.3, Gemini +29.3."),
        (4.12, "Very strong: gains a little", INK, "Judges that think a little rarely tie.")]):
    text(s, PX, y, 3.4, 0.3, head, size=16, bold=True, color=colr, name=f"Panel {k + 1} head")
    text(s, PX, y + 0.34, 3.4, 0.6, body, size=14, color=GREY, line=19, name=f"Panel {k + 1} body")
text(s, PX, 5.1, 3.4, 1.2,
     "Bars are 95% intervals. Ranking is measured with one call. Jev ranks decently and gains "
     "nothing, so ranking skill alone does not decide it.", size=13, color=GREY, italic=True, line=18, name="Panel note")

# ---- 6 why it happens
s = S[5]
strip(s, frame_names(s))
sh = list(s.shapes)
set_runs(sh[0], "Why would asking more hurt?")
set_runs(sh[1], "More calls break ties, and the hidden vote goes with them")
cd = CategoryChartData()
cd.categories = ["GPT Luna", "GPT Terra", "Terra, thinking", "Sol, thinking"]
cd.add_series("One judge call", [r[5] for r in MATH])
cd.add_series("Five judge calls", [r[6] for r in MATH])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(LEFT - 0.1), Inches(1.9), Inches(7.6), Inches(4.5), cd)
gf.name = "Tie chart"
ch = gf.chart
ch.font.name = FONT
ch.has_title = False
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.TOP
ch.legend.include_in_layout = False
chart_font(ch.legend, 13, INK)
xa, ya = ch.category_axis, ch.value_axis
soften(xa, False)
soften(ya, True)
chart_font(xa.tick_labels, 13, INK)
ya.minimum_scale, ya.maximum_scale, ya.major_unit = 0, 100, 25
ya.tick_labels.number_format, ya.tick_labels.number_format_is_linked = '0"%"', False
axis_title(ya, "Problems where the top score is tied")
plot = ch.plots[0]
plot.gap_width, plot.overlap = 70, -8
plot.has_data_labels = True
plot.data_labels.number_format, plot.data_labels.number_format_is_linked = '0.0"%"', False
plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
chart_font(plot.data_labels, 12, INK)
for ser, colr in zip(plot.series, (INK, SAND)):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = colr
    ser.format.line.fill.background()
plot_box(ch, 0.12, 0.13, 0.85, 0.70)
PX = 8.75
bar(s, PX - 0.2, 1.98, 4.3, color=RULE, width=1.0, name="Panel rule")
for k, (y, head, colr, body) in enumerate([
        (1.98, "More calls break ties", INK, "For Luna: 83% of problems tied with one call, 41% with five."),
        (3.3, "The vote goes with them", INK, "Luna's hidden vote adds 9.7 points with one call and 5.1 with five."),
        (4.62, "A weak judge cannot replace it", GOLD,
         "Luna ends at 30.7%. A plain majority vote gets 43.9%.")]):
    text(s, PX, y, 3.7, 0.3, head, size=16, bold=True, color=colr, name=f"Panel {k + 1} head")
    text(s, PX, y + 0.34, 3.7, 0.8, body, size=14, color=GREY, line=19, name=f"Panel {k + 1} body")
text(s, PX, 5.9, 3.7, 0.4, "Same 417 MATH problems.", size=13, color=GREY, italic=True, name="Panel note")


def bullets(slide, items, size=20, start=1.98, numbered=False):
    """v2's takeaway style: a sand rule, then the sentence. items: (text, lines)."""
    y = start
    for k, (words, lines) in enumerate(items):
        h = lines * size * 1.4 / 72
        bar(slide, LEFT + 0.02, y, h, name=f"Bullet {k + 1} bar")
        runs = [(f"{k + 1}.  ", {"bold": True, "color": GOLD})] if numbered else []
        text(slide, LEFT + 0.26, y, 11.0, h, [runs + [(words, {})]], size=size, line=size * 1.4,
             name=f"Bullet {k + 1}")
        y += h + 0.27


# ---- 7 what we cannot claim (the copy of v2's last slide)
s = S[6]
strip(s, frame_names(s))
sh = list(s.shapes)
set_runs(sh[0], "What can we not claim?")
set_runs(sh[1], "The loss we measured is for a judge close to guessing")
set_runs(sh[-1], "7")
bullets(s, [("The judge that lost was close to guessing, and it rated its own answers.", 1),
            ("A judge that ranks better and still picks worse: proved for two answers, "
             "not yet seen clearly in real data.", 2),
            ("One benchmark shows a clear loss. On multiplication, Luna's loss of 4.5 points "
             "has an interval that includes zero.", 2)])

# ---- 8 what to do (v2's last slide)
s = S[7]
names = frame_names(s) | {"Text 8"}  # keep "Thank you. Questions?"
strip(s, names)
sh = list(s.shapes)
set_runs(sh[0], "What should you do?")
set_runs(sh[1], "Check that your judge beats a majority vote before paying for more calls")
set_runs(sh[-1], "8")
bullets(s, [("Record how often the top score is tied, and how you break ties.", 1),
            ("On a small labelled set, compare one judge call with a majority vote.", 1),
            ("If the judge does not beat the vote, use the vote.", 1),
            ("If it does, spend the extra calls on the tied answers.", 1)], numbered=True)

for i, s in enumerate(S, 1):
    notes(s, NOTES[i])

out = HERE / "578ppt_v3.pptx"
prs.save(out)
W, H = prs.slide_width, prs.slide_height
for i, s in enumerate(prs.slides, 1):
    print(f"--- slide {i}")
    for x in s.shapes:
        if x.width is None:
            continue
        t = x.text_frame.text[:40].replace("\n", " ") if x.has_text_frame else ""
        print(f"  {x.name:18s} ({x.left / W:.3f}, {x.top / H:.3f}, {(x.left + x.width) / W:.3f}, "
              f"{(x.top + x.height) / H:.3f})  {t}".encode("ascii", "replace").decode())
print("saved", out)
