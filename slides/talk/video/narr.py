"""The narration: the words of slides/talk/VIDEO_SCRIPT.md, split into beats (paragraphs) and sentences.
Only the lines in SWAP differ from the script, because one synthetic voice reads for three people."""
import re, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("CS578_REPO", HERE.parents[2]))
SCRIPT = next(p for p in (REPO / "slides/talk/VIDEO_SCRIPT.md", HERE.parent / "VIDEO_SCRIPT.md") if p.exists())
SWAP = [
    ("Hello. I'm Nalin Rajput, and with me are Muttaqi Ahmad Alladin and Sai Dhanush Bharata. Our project is called A Tie Is a Vote.",
     "Hello. This is a project by Nalin Rajput, Muttaqi Ahmad Alladin and Sai Dhanush Bharata. It is called A Tie Is a Vote."),
    ("Thank you. We are Nalin, Muttaqi and Sai Dhanush, and we are happy to take questions.",
     "Thank you for watching, from Nalin, Muttaqi and Sai Dhanush."),
]

def sentences(p):
    parts = re.split(r'(?<=[.?!])\s+(?=[A-Z"0-9])', p)
    out, held = [], ""
    for s in parts:                                   # very short sentences are said with the next one
        s = (held + " " + s).strip(); held = ""
        if len(s.split()) <= 3: held = s
        else: out.append(s)
    if held: out[-1:] = [(out[-1] + " " + held)] if out else [held]
    return out

def load():
    n, out = None, {}
    for line in SCRIPT.read_text(encoding="utf-8").splitlines():
        m = re.match(r"## Slide (\d+): (.*)", line)
        if m: n = int(m.group(1)); out[n] = []
        elif line.startswith("## ") or line.strip() == "---": n = None
        elif n and line.strip() and not line.startswith(("**", "|", ">", "#")):
            t = line.strip()
            for a, b in SWAP: t = t.replace(a, b)
            out[n].append(sentences(t))
    assert all(any(b in " ".join(" ".join(x) for x in v) for v in out.values()) for _, b in SWAP), "a SWAP line no longer matches"
    return out
NARR = load()
if __name__ == "__main__":
    for n, beats in NARR.items():
        print(f"== {n}")
        for b, ss in enumerate(beats):
            for k, s in enumerate(ss): print(f"{b}.{k} {s}")
