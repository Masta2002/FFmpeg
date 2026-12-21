"""Write the patch files of the series and the skyjet extras into <out>/<version>/.

usage: export.py <worktree> <tag> <series branch> <extras branch> <out dir> <version> <report_final.json> <sources.json>
"""
import json
import os
import re
import subprocess
import sys

WT, TAG, SERIES, EXTRAS, OUT, VERSION, REPORT, SOURCES = sys.argv[1:9]
BASE_NAMES = {
    "OE-A: 0001-makefile-add-demux-header": "0001-makefile-add-demux-header",
    "OE-A: 0002-fix-mpegts": "0002-fix-mpegts",
    "OE-A: 0003-allow-to-choose-rtmp-impl-at-runtime": "0003-allow-to-choose-rtmp-impl-at-runtime",
    "OE-A: 0004-hls-replace-key-uri": "0004-hls-replace-key-uri",
    "OE-A: 0005-mips64-cpu-detection": "0005-mips64-cpu-detection",
    "OE-A: 0006-optimize-aac": "0006-optimize-aac",
    "OE-A: 0007-increase-buffer-size": "0007-increase-buffer-size",
    "OE-A: 0008-recheck-discard-flags": "0008-recheck-discard-flags",
    "OE-A: 0009-ffmpeg-fix-edit-list-parsing": "0009-ffmpeg-fix-edit-list-parsing",
    "OE-A: 0011-rtsp": "0010-rtsp",
    "OE-A: 0012-dxva2": "0011-dxva2",
    "OE-A: 0013-add-av_stream_get_first_dts-for-chromium": "0012-add-av_stream_get_first_dts-for-chromium",
    "OE-A: ffmpeg_ac4": "0013-ac4-decoder",
}


def git(*a):
    r = subprocess.run(["git", "-C", WT] + list(a), capture_output=True)
    if r.returncode:
        sys.exit("git %s: %s" % (a, r.stderr.decode()))
    return r.stdout.decode("utf-8")


report = json.load(open(REPORT, encoding="utf-8"))
sources = json.load(open(SOURCES, encoding="utf-8"))
names = {g["commit"]: "%04d-%s" % (g["number"], g["name"]) for g in report}
vdir = os.path.join(OUT, VERSION)
os.makedirs(os.path.join(vdir, "extra-skyjet"), exist_ok=True)
rows = []


def write(commit, name, folder):
    patch = git("format-patch", "-1", "-N", "--full-index", "--no-signature", "--stdout", commit)
    path = os.path.join(folder, name + ".patch")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(patch)
    stat = git("show", "--format=", "--shortstat", commit).strip()
    m = re.findall(r"(\d+) (file|insertion|deletion)", stat)
    d = {k: int(v) for v, k in m}
    return d.get("file", 0), d.get("insertion", 0), d.get("deletion", 0)


series = []
for c in git("rev-list", "--reverse", "%s..%s" % (TAG, SERIES)).split():
    subject = git("log", "-1", "--format=%s", c).strip()
    name = BASE_NAMES.get(subject) or names.get(c)
    if not name:
        sys.exit("no name for %s %s" % (c, subject))
    files, ins, dels = write(c, name, vdir)
    series.append(name + ".patch")
    key = next((g["key"] for g in report if g["commit"] == c), None)
    rows.append({"patch": name + ".patch", "subject": subject, "files": files, "ins": ins, "del": dels,
                 "sources": len(sources[key]) if key else 1, "kind": "OE-A base" if subject.startswith("OE-A") else "topic"})
with open(os.path.join(vdir, "series"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(series) + "\n")

extras = []
for i, c in enumerate(git("rev-list", "--reverse", "%s..%s" % (SERIES, EXTRAS)).split(), 1):
    subject = git("log", "-1", "--format=%s", c).strip()
    slug = re.sub(r"[^a-z0-9]+", "-", subject.lower()).strip("-")[:50]
    name = "%04d-%s" % (i, slug)
    files, ins, dels = write(c, name, os.path.join(vdir, "extra-skyjet"))
    extras.append({"patch": "extra-skyjet/%s.patch" % name, "subject": subject, "files": files, "ins": ins, "del": dels})
json.dump({"series": rows, "extras": extras}, open(os.path.join(OUT, "export_%s.json" % VERSION), "w"), indent=1)
for r in rows:
    print("%-55s %3d files +%-6d -%-5d %3d src" % (r["patch"], r["files"], r["ins"], r["del"], r["sources"]))
for e in extras:
    print(e["patch"], e["subject"])
