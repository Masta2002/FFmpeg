"""Map the source commits of the source branch (over the FFmpeg tag) to the
groups of build_series.py; writes sources.json. The OE-A base patches that
stay patches of their own (the commits of <tag>..<base>) are left out.

usage: sources.py <repo> <tag> <base> <final ref> <report.json of build_series.py> <out.json>
"""
import json
import subprocess
import sys

REPO, TAG, BASE, FINAL, REPORT, OUT = sys.argv[1:7]

# commits whose change a later commit takes back, or that a topic patch takes in
NOTES = {
    "OE-A: 0002-fix-mpegts": "OE-A 0002, undone by 76480da69e: in no patch",
    "avformat/mpegts: export the stream id side data again": "undoes OE-A 0002: in no patch",
    "OE-A: 0004-hls-replace-key-uri": "OE-A 0004",
    "OE-A: 0005-mips64-cpu-detection": "OE-A 0005, its MIPS32 part is back with db7e9f8d74",
    "OE-A: 0008-recheck-discard-flags": "OE-A 0008, undone by b8eb055885",
}
NOTE_PREFIX = {
    "avformat/hls: recheck the discard flags during playback": "undoes OE-A 0008, keeps the playlist reset",
}


def git(*a):
    return subprocess.run(["git", "-C", REPO] + list(a), capture_output=True, text=True,
                          encoding="utf-8").stdout


report = json.loads(open(REPORT, encoding="utf-8").read().split("\nDIFF TO FINAL")[0])
owner = {}
for g in report:
    for f in g["files"]:
        owner.setdefault(f, []).append(g["key"])
SHARED = {"configure", "doc/demuxers.texi", "libavformat/Makefile", "tests/fate/libavformat.mak"}

kept = set(git("log", "--format=%s", "%s..%s" % (TAG, BASE)).splitlines())
commits = git("rev-list", "--reverse", "--topo-order", "--no-merges", "%s..%s" % (TAG, FINAL)).split()
groups = {g["key"]: [] for g in report}
for c in commits:
    h, author, date, subject = git("log", "-1", "--format=%h%x09%an%x09%ad%x09%s", "--date=short", c).strip().split("\t", 3)
    if subject in kept:
        continue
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
    note = NOTES.get(subject) or next((n for p, n in NOTE_PREFIX.items() if subject.startswith(p)), "")
    entry = {"hash": h, "author": author, "date": date, "subject": subject, "groups": keys,
             "note": note, "files": [f for f in files if not f.endswith(".pyc")]}
    for k in keys:
        groups[k].append(entry)
json.dump(groups, open(OUT, "w", encoding="utf-8"), indent=1)
for k, v in groups.items():
    print(k, len(v))
