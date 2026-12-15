"""Lay the narration under each rendered slide, join the 23 parts and write captions.
python assemble.py  ->  A Tie Is a Vote.mp4 and .srt"""
import json, re, subprocess, sys
import numpy as np, soundfile as sf, av, imageio_ffmpeg
from narr import HERE, NARR
FF, SR, FPS = imageio_ffmpeg.get_ffmpeg_exe(), 24000, 30
q = sys.argv[1] if len(sys.argv) > 1 else "high"; OUT = HERE / ("A Tie Is a Vote.mp4" if q == "high" else "preview.mp4"); B = HERE / "build"
def run(*a): subprocess.run([FF, "-v", "error", "-y", *map(str, a)], check=True)
def stamp(t): ms = round(t * 1000); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
def cues(text, start, dur, n=84):
    """Split a long sentence into cues of at most n characters, at commas where possible."""
    out = []
    while len(text) > n:
        cut = max((m.end() for m in re.finditer(r"[,:;] ", text[:n]) if m.end() > 25), default=0) or text.rfind(" ", 0, n) + 1
        out.append(text[:cut].strip()); text = text[cut:]
    out.append(text.strip()); tot = sum(map(len, out)); t = start
    for c in out: d = dur * len(c) / tot; yield t, t + d, c; t += d
parts, srt, at, audio = [], [], 0.0, []
for n in NARR:
    v = B / f"{q}/{n:02d}.mp4"; c = av.open(str(v)); s = c.streams.video[0]; frames = s.frames; assert frames and round(float(s.average_rate)) == FPS, v; dur = frames / FPS
    tl = json.loads((HERE / f"timeline/{n:02d}.json").read_text()); assert abs(tl["total"] - dur) < .3, (n, tl["total"], dur); assert len(tl["clips"]) == sum(map(len, NARR[n])), n
    x = np.zeros(round(dur * SR), np.float32)
    for k in tl["clips"]:
        a, sr = sf.read(HERE / f"audio/{k['key']}.wav", dtype="float32"); assert sr == SR; i = round(k["start"] * SR); assert i + len(a) <= len(x), (n, k); assert np.abs(x[i:i + len(a)]).max() == 0, ("overlap", n, k); x[i:i + len(a)] = a
        srt += list(cues(k["text"], at + k["start"], k["dur"]))
    audio.append(x); parts.append(v); at += dur
x = np.concatenate(audio); x *= 10 ** (-1 / 20) / np.abs(x).max(); sf.write(B / "narration.wav", x, SR)
(B / "list.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
S = OUT.with_suffix(".srt"); S.write_text("\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{t}\n" for i, (a, b, t) in enumerate(srt, 1)), encoding="utf-8")
run("-f", "concat", "-safe", 0, "-i", B / "list.txt", "-i", B / "narration.wav", "-i", S, "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
    "-c:a", "aac", "-b:a", "160k", "-ar", 48000, "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-metadata", "title=A Tie Is a Vote", "-movflags", "+faststart", B / "tmp.mp4")
(B / "tmp.mp4").replace(OUT); print(OUT.name, f"{at/60:.2f} min", len(srt), "captions", f"{OUT.stat().st_size/1e6:.1f} MB")
