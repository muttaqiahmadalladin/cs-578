"""Voice every sentence with Kokoro. Clips are cached by a hash of the spoken text.
python tts.py [slide ...]   writes audio/<key>.wav and audio/durations.json"""
import sys, json, re, hashlib
from pathlib import Path
from narr import NARR, HERE
VOICE, SPEED, SR = "af_heart", 0.82, 24000
SAY = [(r"\bBest-of-N\b", "best of N"), (r"\bN\b", "en"), (r"\bMATH\b", "math"), (r"\bJev\b", "Jev"),
       (r"\bAlladin\b", "Alla-deen"), (r"\bMuttaqi\b", "Muttahkee"), (r"\bDhanush\b", "Danoosh"), (r"\bRajput\b", "Raajpoot"), (r"\bNalin\b", "Nahlin"),
       (r"\b0\.15\b", "zero point 1 5"), (r"\b0\.(\d)\b", r"zero point \1"), (r"\b0\b", "zero"), (r"2,000", "two thousand"), (r"\b900\b", "nine hundred"), (r"made-up", "made up")]
PH = [("mˈʌɾɑːkˌiː", "mʊtˈɑːki"), ("dˈænuːʃ", "dənˈuːʃ"), ("bæɹˈɑːɾə", "bˈɑːɹətə")]   # names, in phonemes
def spoken(s):
    for a, b in SAY: s = re.sub(a, b, s)
    return s
def named(s): return "Muttahkee" in spoken(s)
def key(s): return hashlib.sha1(f"{VOICE}|{SPEED}|{spoken(s)}{'|ph2' if named(s) else ''}".encode()).hexdigest()[:16]
if __name__ == "__main__":
    import numpy as np, soundfile as sf
    from concurrent.futures import ThreadPoolExecutor
    from kokoro_onnx import Kokoro
    A = HERE / "audio"; A.mkdir(exist_ok=True)
    k = Kokoro(str(HERE / "models/kokoro-v1.0.onnx"), str(HERE / "models/voices-v1.0.bin"))
    def trim(x):
        a = np.abs(x); i = np.where(a > max(a.max() * 0.012, 1e-4))[0]; m = int(0.04 * SR)
        return x if len(i) == 0 else x[max(0, i[0] - m): i[-1] + m]
    want = [int(a) for a in sys.argv[1:]] or list(NARR)
    for n in want:
        for b in NARR[n]:
            for s in b:
                w = A / f"{key(s)}.wav"
                if not w.exists():
                    t = spoken(s)
                    if named(s):
                        t = k.tokenizer.phonemize(t, "en-us")
                        for a, c in PH: t = t.replace(a, c)
                    x, _ = k.create(t, is_phonemes=named(s), voice=VOICE, speed=SPEED, lang="en-us")
                    sf.write(w, trim(np.asarray(x, dtype=np.float32)), SR)
        print("voiced slide", n, flush=True)
    D = {w.stem: round(sf.info(w).frames / SR, 4) for w in A.glob("*.wav")}
    (A / "durations.json").write_text(json.dumps(D, indent=1))
    tot = sum(D[key(s)] for n in want for b in NARR[n] for s in b); ns = sum(len(b) for n in want for b in NARR[n])
    print(f"speech {tot/60:.2f} min, {ns} sentences")
