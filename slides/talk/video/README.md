# Video of the talk

A 27-minute narrated video of the v4 deck. Each scene uses a real slide as its background. Manim uncovers the parts of the slide as the narration reaches them and draws on top. The voice is Kokoro (`af_heart`), a synthetic voice. The finished mp4 is not in Git because of its size.

| File | What it does |
| --- | --- |
| `narr.py` | Reads the narration from [VIDEO_SCRIPT.md](../VIDEO_SCRIPT.md), one entry per sentence. The opening and the thank-you line are changed because one voice speaks for three people |
| `sim.py` | Computes every plotted number from the saved results into `sim.json` |
| `tts.py` | Voices the sentences into `audio/` |
| `lib.py` | Drawing helpers, timing, and covers over the slides |
| `scenes_a.py`, `scenes_b.py` | Slides 1 to 12 and 13 to 23 |
| `render.py` | Renders the slides in parallel |
| `sheet.py` | Contact sheets, one frame per sentence, for checking |
| `assemble.py` | Adds the narration, joins the parts and writes captions |

## Rebuild

1. `pip install manim kokoro-onnx soundfile imageio-ffmpeg av pillow`
2. Put `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the [kokoro-onnx releases](https://github.com/thewh1teagle/kokoro-onnx/releases) in `models/`.
3. Export `578ppt_v4.pptx` as 1920 x 1080 images to `slides/s01.png` to `slides/s23.png`, and put the Libre Franklin ttf files in `fonts/`.
4. Run `python sim.py ../../..`, `python tts.py`, `python render.py high` and `python assemble.py`.
