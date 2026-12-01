#!/usr/bin/env python3
"""Publish the current commit as a new version of the project's Zenodo record.

    ZENODO_TOKEN=... python scripts/zenodo_new_version.py            # publish
    ZENODO_TOKEN=... python scripts/zenodo_new_version.py --dry-run  # stop before publishing

Zenodo never lets the files of a published record change. Instead every record has two DOIs:
a version DOI for one fixed snapshot, and a concept DOI that always resolves to the newest
version. This script adds a version under the same concept DOI,

    10.5281/zenodo.24727222   (cite this one: it never changes)

so the DOI people cite stays the same while the content follows the repository.

Each version holds the paper PDF and a zip of the tracked files at the commit (git archive, so
git-ignored files such as secrets.yaml are never included). Standard library only. The token
needs the scopes deposit:write and deposit:actions and must come from the environment.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = os.environ.get("ZENODO_API", "https://zenodo.org/api")
CONCEPT = "24727222"   # concept record id (all versions)
FIRST = "24727223"     # first published version
PDF_NAME = "when-does-more-sampling-hurt.pdf"
ZIP_NAME = "best-of-n-code-and-data.zip"


def call(method, url, token, data=None, content_type="application/json"):
    body = data if isinstance(data, (bytes, type(None))) else json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, method=method, headers={
        "Authorization": f"Bearer {token}", "Content-Type": content_type,
        "Accept": "application/json", "User-Agent": "zenodo-new-version/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"Zenodo {method} {url.split('?')[0]} failed: HTTP {e.code} {e.read().decode(errors='replace')[:500]}")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="prepare the draft but do not publish it")
    args = ap.parse_args()
    token = os.environ.get("ZENODO_TOKEN") or sys.exit("Set ZENODO_TOKEN in the environment.")

    sha, short = git("rev-parse", "HEAD"), git("rev-parse", "--short", "HEAD")
    subject = git("log", "-1", "--format=%s")
    zip_bytes = subprocess.run(
        ["git", "archive", "--format=zip", "--prefix=best-of-n-imperfect-verifier/", "HEAD"],
        cwd=ROOT, check=True, capture_output=True).stdout
    pdf_bytes = (ROOT / "paper" / "main.pdf").read_bytes()

    latest = call("GET", f"{API}/records/{FIRST}/versions/latest", token)
    latest_id = latest["id"]
    done = (latest.get("metadata", {}).get("version") or "")
    if short in done:
        print(f"commit {short} is already the latest Zenodo version ({latest.get('doi')}); nothing to do")
        return

    new = call("POST", f"{API}/deposit/depositions/{latest_id}/actions/newversion", token)
    draft = call("GET", new["links"]["latest_draft"], token)
    for f in draft.get("files", []):  # the draft starts with the previous version's files
        call("DELETE", f"{API}/deposit/depositions/{draft['id']}/files/{f['id']}", token)
    for name, data in ((PDF_NAME, pdf_bytes), (ZIP_NAME, zip_bytes)):
        call("PUT", f"{draft['links']['bucket']}/{name}", token, data, "application/octet-stream")

    meta = dict(draft["metadata"])
    meta.pop("doi", None)  # let Zenodo mint the version DOI
    meta["version"] = f"{datetime.date.today().isoformat()}-{short}"
    meta["publication_date"] = datetime.date.today().isoformat()
    note = f"Snapshot of commit {sha}: {subject}"
    meta["notes"] = note[:1000]
    call("PUT", f"{API}/deposit/depositions/{draft['id']}", token, {"metadata": meta})

    if args.dry_run:
        print(f"draft {draft['id']} prepared with 2 files; not published (dry run)")
        return
    pub = call("POST", f"{API}/deposit/depositions/{draft['id']}/actions/publish", token)
    print(f"published version {meta['version']}: {pub.get('doi')}  (concept DOI 10.5281/zenodo.{CONCEPT} now points here)")


if __name__ == "__main__":
    main()
