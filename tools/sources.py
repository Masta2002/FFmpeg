"""Map the source commits of release/9.0-oe (over n9.0.3, without the 13 OE-A
base patches) to the groups of build_series.py; writes sources.json.

usage: sources.py <repo> <final ref> <report.json of build_series.py> <out.json>
"""
import json
import subprocess
import sys

REPO, FINAL, REPORT, OUT = sys.argv[1:5]


def git(*a):
    return subprocess.run(["git", "-C", REPO] + list(a), capture_output=True, text=True,
                          encoding="utf-8").stdout


report = json.loads(open(REPORT, encoding="utf-8").read().split("\nDIFF TO FINAL")[0])
owner = {}
for g in report:
    for f in g["files"]:
        owner.setdefault(f, []).append(g["key"])
SHARED = {"configure", "doc/demuxers.texi", "libavformat/Makefile", "tests/fate/libavformat.mak"}

commits = git("rev-list", "--reverse", "--topo-order", "--no-merges", "n9.0.3.." + FINAL).split()[13:]
groups = {g["key"]: [] for g in report}
for c in commits:
    h, author, date, subject = git("log", "-1", "--format=%h%x09%an%x09%ad%x09%s", "--date=short", c).strip().split("\t", 3)
    files = git("show", "--format=", "--name-only", c).split()
    keys = []
    for f in files:
        if f in SHARED or f not in owner:
            continue
        for k in owner[f]:
            if k not in keys:
                keys.append(k)
    if not keys:
        s = subject.lower()
        keys = [k for k in ("mpegts", "hls", "dash") if k in s] or ["build"]
    entry = {"hash": h, "author": author, "date": date, "subject": subject, "groups": keys,
             "files": [f for f in files if not f.endswith(".pyc")]}
    for k in keys:
        groups[k].append(entry)
json.dump(groups, open(OUT, "w", encoding="utf-8"), indent=1)
for k, v in groups.items():
    print(k, len(v))
