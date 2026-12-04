"""Prove when the repository existed, with two outside timestamps.

    python scripts/timestamp.py stamp LABEL     # e.g. LABEL = 2026-12-04-preregistration
    python scripts/timestamp.py upgrade LABEL   # a few hours later: complete the Bitcoin proof
    python scripts/timestamp.py verify LABEL    # anyone, any time: check files and both proofs

Why: git commit dates are set by the committing machine, and history can be rewritten and
force-pushed, so a commit alone proves nothing about time. This script fixes the content of
every tracked file at a commit and has two independent services timestamp it:

1. `stamp` needs a clean working tree. It writes timestamps/LABEL/MANIFEST.sha256: the commit id
   and the SHA-256 of every tracked file (`git ls-files`). One hash, the SHA-256 of that
   manifest, then stands for the whole repository at that commit.
2. OpenTimestamps (MANIFEST.sha256.ots) anchors that hash in the Bitcoin blockchain. Free; the
   proof is pending for a few hours, then `upgrade` completes it.
3. FreeTSA (MANIFEST.sha256.tsr) returns an RFC 3161 token: the time, signed by a timestamp
   authority. Its certificates are saved next to it (tsa.crt, cacert.pem) so verification needs
   nothing else.

Only the hash leaves the machine. Commit timestamps/LABEL afterwards. A changed file, a rewritten
history or a backdated commit cannot match a manifest whose hash was timestamped earlier.

Needs the OpenTimestamps client in .tools/ (python3 -m venv .tools && .tools/bin/pip install
opentimestamps-client) and openssl.
"""
import hashlib
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                           check=True).stdout.strip())
OTS = Path(__file__).resolve().parent.parent / ".tools" / "bin" / "ots"
TSA = "https://freetsa.org/tsr"
CERTS = {"tsa.crt": "https://freetsa.org/files/tsa.crt", "cacert.pem": "https://freetsa.org/files/cacert.pem"}


def git(*args, binary=False):
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout
    return out if binary else out.decode()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def rel(c):
    """Paths relative to the repository root: openssl 3 cuts certificate paths at spaces."""
    return str(c.relative_to(ROOT)) if isinstance(c, Path) and c.is_relative_to(ROOT) else str(c)


def run(cmd, **kw):
    cmd = [rel(c) for c in cmd]
    print("$", " ".join(cmd))
    return subprocess.run(cmd, cwd=ROOT, check=True, **kw)


def stamp(label):
    if git("status", "--porcelain").strip():
        raise SystemExit("commit or stash every change first: the manifest must describe a commit")
    folder = ROOT / "timestamps" / label
    if folder.exists():
        raise SystemExit(f"{folder.relative_to(ROOT)} exists already")
    commit = git("rev-parse", "HEAD").strip()
    files = [f for f in git("ls-files", "-z").split("\0") if f]
    lines = [f"# commit {commit}", f"# files {len(files)}"]
    lines += [f"{sha256(git('cat-file', 'blob', f'{commit}:{f}', binary=True))}  {f}" for f in files]
    folder.mkdir(parents=True)
    manifest = folder / "MANIFEST.sha256"
    manifest.write_text("\n".join(lines) + "\n")
    digest = sha256(manifest.read_bytes())
    print(f"manifest of {len(files)} files at commit {commit[:12]}; its SHA-256 is {digest}")

    run([OTS, "stamp", manifest])                                     # writes MANIFEST.sha256.ots

    query = folder / "request.tsq"
    run(["openssl", "ts", "-query", "-data", manifest, "-no_nonce", "-sha256", "-cert", "-out", query])
    req = urllib.request.Request(TSA, data=query.read_bytes(),
                                 headers={"Content-Type": "application/timestamp-query"})
    with urllib.request.urlopen(req, timeout=60) as r:
        (folder / "MANIFEST.sha256.tsr").write_bytes(r.read())
    query.unlink()
    for name, url in CERTS.items():
        with urllib.request.urlopen(url, timeout=60) as r:
            (folder / name).write_bytes(r.read())
    (folder / "README.md").write_text(
        f"# Timestamp {label}\n\nCommit `{commit}`, {len(files)} tracked files.\n"
        f"SHA-256 of `MANIFEST.sha256`: `{digest}`.\n\n"
        "Check with `python scripts/timestamp.py verify " + label + "` (see that script).\n")
    verify(label)


def upgrade(label):
    run([OTS, "upgrade", ROOT / "timestamps" / label / "MANIFEST.sha256.ots"])


def verify(label):
    folder = ROOT / "timestamps" / label
    manifest = folder / "MANIFEST.sha256"
    lines = manifest.read_text().splitlines()
    commit = lines[0].split()[-1]
    bad = []
    for line in lines[2:]:
        h, f = line.split("  ", 1)
        try:
            ok = sha256(git("cat-file", "blob", f"{commit}:{f}", binary=True)) == h
        except subprocess.CalledProcessError:
            ok = False
        if not ok:
            bad.append(f)
    print(f"files: {len(lines) - 2 - len(bad)} of {len(lines) - 2} match commit {commit[:12]}"
          + (f"; MISMATCH: {bad[:5]}" if bad else ""))
    print(f"SHA-256 of the manifest: {sha256(manifest.read_bytes())}")
    tsr = folder / "MANIFEST.sha256.tsr"
    run(["openssl", "ts", "-verify", "-data", manifest, "-in", tsr, "-CAfile", folder / "cacert.pem",
         "-untrusted", folder / "tsa.crt"])
    when = subprocess.run(["openssl", "ts", "-reply", "-in", rel(tsr), "-text"], cwd=ROOT,
                          capture_output=True, text=True).stdout
    print("RFC 3161 time:", next((l.split(":", 1)[1].strip() for l in when.splitlines() if l.startswith("Time stamp")), "?"))
    info = subprocess.run([str(OTS), "info", str(folder / "MANIFEST.sha256.ots")], capture_output=True, text=True).stdout
    print("OpenTimestamps:", "Bitcoin attestation present" if "BitcoinBlockHeaderAttestation" in info
          else "pending (run `upgrade` once a Bitcoin block has confirmed it, usually within hours)")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("stamp", "upgrade", "verify"):
        raise SystemExit(__doc__)
    {"stamp": stamp, "upgrade": upgrade, "verify": verify}[sys.argv[1]](sys.argv[2])
