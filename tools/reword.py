"""Rewrite the messages of the group commits of build_series.py (same trees).

usage: reword.py <worktree> <tag> <base> <final ref> <report.json> <sources.json>
Moves the current branch to the reworded commits.
"""
import json
import subprocess
import sys

WT, TAG, BASE, FINAL, REPORT, SOURCES = sys.argv[1:7]


def git(*a, inp=None):
    r = subprocess.run(["git", "-C", WT] + list(a), capture_output=True, input=inp.encode("utf-8") if inp else None)
    if r.returncode:
        sys.exit("git %s: %s" % (a, r.stderr.decode()))
    return r.stdout.decode("utf-8").strip()


FIRST = int(git("rev-list", "--count", "%s..%s" % (TAG, BASE))) + 1  # after the OE-A base patches
report = json.loads(open(REPORT, encoding="utf-8").read().split("\nDIFF TO FINAL")[0])
sources = json.load(open(SOURCES, encoding="utf-8"))
final_sha = git("rev-parse", "--short=10", FINAL)
num = {g["key"]: FIRST + i for i, g in enumerate(report)}

parent = git("rev-parse", BASE)
for g in report:
    lines = [g["subject"], "",
             "Part of the topic series over n9.0.3, cut from oe-alliance/FFmpeg",
             "release/9.0-oe %s: this patch takes the state of its files there." % final_sha,
             "", "Files:"]
    lines += ["  " + f for f in g["files"]]
    lines += ["", "Source commits (release/9.0-oe, oldest first; * = also in another patch):"]
    for e in sources[g["key"]]:
        others = [k for k in e["groups"] if k != g["key"]]
        mark = "*" if others else " "
        extra = " [also %s]" % ", ".join("%04d" % num[k] for k in others) if others else ""
        note = " (%s)" % e["note"] if e.get("note") else ""
        lines.append("%s %s %s %s%s%s" % (mark, e["date"], e["hash"], e["subject"], note, extra))
    msg = "\n".join(lines) + "\n"
    tree = git("rev-parse", g["commit"] + "^{tree}")
    parent = git("commit-tree", tree, "-p", parent, "-F", "-", inp=msg)
    g["commit"] = parent
    g["number"] = num[g["key"]]
git("update-ref", "-m", "reword group commits", "HEAD", parent)
json.dump(report, open(REPORT.replace(".json", "_final.json"), "w", encoding="utf-8"), indent=1)
print(git("log", "--oneline", "-10"))
print("diff to final:", git("diff", "--stat", "HEAD", FINAL) or "none")
