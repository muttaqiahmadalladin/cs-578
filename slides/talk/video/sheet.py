"""Contact sheets: for each slide, a frame near the end of every sentence.  python sheet.py low 4 5"""
import sys, json, av
from PIL import Image, ImageDraw
from narr import HERE
q = sys.argv[1]
for n in map(int, sys.argv[2:]):
    tl = json.loads((HERE / f"timeline/{n:02d}.json").read_text()); ts = [(c["start"] + c["dur"] - .05, f"{c['beat']}.{c['k']}") for c in tl["clips"]]
    c = av.open(str(HERE / f"build/{q}/{n:02d}.mp4")); F = []; i = 0
    for fr in c.decode(video=0):
        while i < len(ts) and fr.time >= ts[i][0]:
            im = fr.to_image().resize((640, 360)); ImageDraw.Draw(im).text((585, 4), ts[i][1], fill="red", font_size=20); F.append(im); i += 1
    W = Image.new("RGB", (3 * 644, ((len(F) + 2) // 3) * 364), "gray")
    for k, im in enumerate(F): W.paste(im, ((k % 3) * 644, (k // 3) * 364))
    W.save(HERE / f"chk/{n:02d}.png"); print(n, len(F), "of", len(ts), "frames", W.size, f"{tl['total']:.1f}s")
