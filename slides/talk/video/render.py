"""Render slides in parallel, one process each.  python render.py low|high [slide ...]   ->  build/<quality>/NN.mp4"""
import sys, subprocess, shutil, time
from concurrent.futures import ThreadPoolExecutor
from narr import HERE
if sys.argv[1] == "one":
    q, n = sys.argv[2], int(sys.argv[3])
    from manim import config
    w, h = {"low": (854, 480), "high": (1920, 1080)}[q]
    config.media_dir = str(HERE / f"build/tmp_{q}/{n:02d}"); config.pixel_width, config.pixel_height, config.frame_rate = w, h, 30
    config.progress_bar = "none"; config.verbosity = "ERROR"; config.disable_caching = True; config.output_file = f"{n:02d}"
    import scenes_a, scenes_b
    sc = getattr(scenes_a if n < 13 else scenes_b, f"S{n:02d}")(); sc.render()
    (HERE / f"build/{q}").mkdir(parents=True, exist_ok=True); shutil.copy(sc.renderer.file_writer.movie_file_path, HERE / f"build/{q}/{n:02d}.mp4")
else:
    q, ns = sys.argv[1], [int(a) for a in sys.argv[2:]] or list(range(1, 24))
    def go(n):
        t = time.time(); r = subprocess.run([sys.executable, __file__, "one", q, str(n)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {n:02d} {time.time()-t:.0f}s", "" if r.returncode == 0 else (r.stdout + r.stderr)[-900:], flush=True)
    with ThreadPoolExecutor(8) as ex: list(ex.map(go, ns))
    print("finished")
