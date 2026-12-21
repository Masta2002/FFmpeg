"""Build the topic patch series of oe-alliance/FFmpeg release/9.0-oe over n9.0.3.

usage: build_series.py <worktree> <base commit = the tag + the OE-A base patches that stay patches of their own> <final ref>
Commits one patch per group in GROUPS order on top of <base> in <worktree>.
Every group takes its files as they are in <final>; the four shared files are
split by hunk or line. The last tree is checked against <final>.
"""
import collections
import json
import re
import subprocess
import sys

WT, BASE, FINAL = sys.argv[1], sys.argv[2], sys.argv[3]


def git(*args, check=True, binary=False):
    r = subprocess.run(["git", "-C", WT] + list(args), capture_output=True, check=False)
    if check and r.returncode:
        sys.exit("git %s failed: %s" % (" ".join(args), r.stderr.decode(errors="replace")))
    return r.stdout if binary else r.stdout.decode("utf-8", errors="replace")


# group key, file name of the patch, subject, files owned completely
GROUPS = [
    ("build", "build-mips-isa-and-make-races", "build: MIPS ISA checks (no MIPS64r6 check, MIPS32 R5/R6 check), make races",
     ["ffbuild/common.mak", "libswscale/x86/Makefile"]),
    ("io", "avformat-http-tls-options-for-nested-requests",
     "avformat/http, avformat/aviobuf: TLS options and low speed limit for nested requests",
     ["libavformat/http.c", "libavformat/aviobuf.c", "doc/protocols.texi"]),
    ("mov", "avformat-mov-cenc-keys", "avformat/mov: CENC keys by KID, key requests and retries",
     ["libavformat/mov.c", "libavformat/isom.h", "libavformat/avformat.c", "libavformat/internal.h"]),
    ("mpegts", "avformat-mpegts", "avformat/mpegts, mpegtsenc: ATSC E-AC-3 without probing, AAC dejitter in the muxer",
     ["libavformat/mpegts.c", "libavformat/mpegtsenc.c", "doc/muxers.texi",
      "libavformat/tests/mpegtsenc.c", "libavformat/tests/mpegts_probe.c", "tests/mpegts_stream_id.py"]),
    ("subs", "avformat-webvtt-subtitles", "avformat/webvttdec, subtitles: STYLE/REGION, X-TIMESTAMP-MAP, seek",
     ["libavformat/webvttdec.c", "libavformat/subtitles.c"]),
    ("dash", "avformat-dashdec", "avformat/dashdec: live, seek, Periods, CENC and subtitle fixes",
     ["libavformat/dashdec.c", "libavformat/tests/dash_live.c", "libavformat/tests/dash_http.c",
      "tests/dash_http.py"]),
    ("hls", "avformat-hls", "avformat/hls: discontinuities, EVENT, rendition switching, CENC, keys, subtitles",
     ["libavformat/hls.c", "libavformat/tests/hls_selection.c", "libavformat/tests/hls_http.c",
      "libavformat/tests/hls_subtitle.c", "tests/hls_http.py", "tests/hls_subtitle.py", "tests/fate/hlsenc.mak",
      "tests/ref/fate/hls-discontinuity", "tests/ref/fate/hls-discontinuity-notag-live",
      "tests/ref/fate/hls-discontinuity-seek", "tests/ref/seek/hls", "tests/.gitignore"]),
    ("ac4", "avcodec-ac4dec-robustness", "avcodec/ac4dec: robustness fixes for the OE-A AC-4 decoder",
     ["libavcodec/ac4dec.c", "tests/ac4dec.py"]),
    ("fftools", "fftools-stream-selection", "fftools/ffmpeg: stream specifiers by codec, resolution and bandwidth selectors",
     ["fftools/cmdutils.c", "fftools/cmdutils.h", "fftools/ffmpeg_demux.c", "fftools/ffmpeg_mux_init.c",
      "fftools/ffmpeg_opt.c", "doc/ffmpeg.texi", "doc/fftools-common-opts.texi", "tests/fate/ffmpeg.mak"]),
]
SHARED = ["configure", "doc/demuxers.texi", "libavformat/Makefile", "tests/fate/libavformat.mak"]
ORDER = [g[0] for g in GROUPS]


def owner_of(path):
    for key, _, _, files in GROUPS:
        if path in files:
            return key
    if path.startswith("tests/ref/fate/ffmpeg-"):
        return "fftools"
    return None


def keyword_group(text):
    t = text.lower()
    for kw, grp in (("mpegts", "mpegts"), ("hls", "hls"), ("dash", "dash"), ("mips", "build")):
        if kw in t:
            return grp
    return None


def hunks(path):
    out = git("diff", "-U0", BASE, FINAL, "--", path)
    result = []
    cur = None
    for line in out.split("\n"):
        m = re.match(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
        if m:
            old_start, old_len = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
            cur = {"old_start": old_start, "old_len": old_len, "minus": [], "plus": []}
            result.append(cur)
        elif cur is not None and line.startswith("-") and not line.startswith("---"):
            cur["minus"].append(line[1:])
        elif cur is not None and line.startswith("+") and not line.startswith("+++"):
            cur["plus"].append(line[1:])
    return result


def texi_section(base_lines, line_no):
    """the @section the base line line_no (1-based) stands in"""
    for i in range(min(line_no, len(base_lines)) - 1, -1, -1):
        if base_lines[i].startswith("@section "):
            return base_lines[i][len("@section "):].strip()
    return ""


def shared_plan(path, base_lines):
    """per hunk: (hunk, group of the whole hunk) or (hunk, [group per plus line])"""
    plan = []
    for h in hunks(path):
        if path == "doc/demuxers.texi":
            sec = texi_section(base_lines, h["old_start"])
            grp = {"dash": "dash", "hls": "hls", "mov/mp4/3gp/QuickTime": "mov"}.get(sec)
            if grp is None:
                grp = "mov" if sec.startswith("mov") else None
            if grp is None:
                sys.exit("demuxers.texi: no group for section %r" % sec)
            plan.append((h, grp))
        elif path == "configure":
            grp = keyword_group(" ".join(h["minus"] + h["plus"]))
            if grp is None:
                sys.exit("configure: no group for hunk at %d" % h["old_start"])
            plan.append((h, grp))
        else:
            if h["minus"]:
                sys.exit("%s: hunk with removed lines at %d" % (path, h["old_start"]))
            groups, last = [], None
            for line in h["plus"]:
                grp = keyword_group(line) or last
                if grp is None:
                    sys.exit("%s: no group for line %r" % (path, line))
                groups.append(grp)
                last = grp
            plan.append((h, groups))
    return plan


def shared_content(base_lines, plan, upto):
    """base with the hunks / lines of the groups up to index upto applied"""
    allowed = set(ORDER[:upto + 1])
    out = []
    pos = 0  # next base line index (0-based)
    for h, grp in plan:
        # with -U0, a pure addition has old_len 0 and old_start = the line it follows
        start = h["old_start"] - 1 if h["old_len"] else h["old_start"]
        out.extend(base_lines[pos:start])
        pos = start
        if isinstance(grp, str):
            if grp in allowed:
                out.extend(h["plus"])
            else:
                out.extend(base_lines[pos:pos + h["old_len"]])
            pos += h["old_len"]
        else:
            out.extend(l for l, g in zip(h["plus"], grp) if g in allowed)
            pos += h["old_len"]
    out.extend(base_lines[pos:])
    return out


def blob(ref, path):
    r = subprocess.run(["git", "-C", WT, "show", "%s:%s" % (ref, path)], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def main():
    changed = git("diff", "--name-only", BASE, FINAL).split()
    unknown = [p for p in changed if p not in SHARED and owner_of(p) is None]
    if unknown:
        sys.exit("files without a group: %s" % unknown)
    plans = {}
    for p in SHARED:
        base = blob(BASE, p).decode("utf-8")
        trailing = base.endswith("\n")
        lines = base.split("\n")
        if trailing:
            lines = lines[:-1]
        plans[p] = (lines, shared_plan(p, lines), trailing)
        final = blob(FINAL, p).decode("utf-8")
        rebuilt = "\n".join(shared_content(lines, plans[p][1], len(ORDER) - 1)) + ("\n" if trailing else "")
        if rebuilt != final:
            sys.exit("%s: hunk rebuild does not give the final file" % p)

    git("checkout", "-q", "--detach", BASE)
    report = []
    for idx, (key, name, subject, _files) in enumerate(GROUPS):
        touched = []
        for p in changed:
            if p in SHARED:
                lines, plan, trailing = plans[p]
                if not any((g == key if isinstance(g, str) else key in g) for _, g in plan):
                    continue
                text = "\n".join(shared_content(lines, plan, idx)) + ("\n" if trailing else "")
                with open("%s/%s" % (WT, p), "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
                touched.append(p)
            elif owner_of(p) == key:
                data = blob(FINAL, p)
                import os
                full = "%s/%s" % (WT, p)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "wb") as f:
                    f.write(data)
                mode = git("ls-tree", FINAL, "--", p).split()[0]
                git("add", "--chmod=%s" % ("+x" if mode == "100755" else "-x"), "--", p)
                touched.append(p)
        git("add", "--", *touched)
        git("commit", "-q", "-m", subject)
        report.append({"key": key, "name": name, "subject": subject, "files": touched,
                       "commit": git("rev-parse", "HEAD").strip()})
    left = git("diff", "--stat", "HEAD", FINAL).strip()
    print(json.dumps(report, indent=1))
    print("DIFF TO FINAL:", left or "none")


main()
