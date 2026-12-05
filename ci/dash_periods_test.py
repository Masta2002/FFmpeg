#!/usr/bin/env python3
"""DASH manifests with several Periods: ffmpeg (-c copy -f framecrc) against
public test streams, then the timestamps of each output stream.

usage: dash_periods_test.py FFMPEG OUTDIR LABEL

A local proxy (port 8099) passes livesim2 through and sets startover="1" on
the MPD, for the startover tests."""
import http.server
import json
import os
import re
import socketserver
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

FF, OUT, LABEL = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)

LS = "https://livesim2.dashif.org/livesim2/"
AK = "https://dash.akamaized.net/dash264/"
PROXY = "http://127.0.0.1:8099/ls/"

# name, url, input options, output options, wall timeout (s)
TESTS = [
    ("static_5a_full", AK + "TestCases/5a/nomor/1.mpd", [], ["-t", "700"], 400),
    ("static_5a_seek300", AK + "TestCases/5a/nomor/1.mpd", ["-copyts"], ["-t", "30"], 200),
    ("static_5a_seek240", AK + "TestCases/5a/nomor/1.mpd", ["-copyts"], ["-t", "30"], 200),
    ("static_5b_full", AK + "TestCases/5b/nomor/6.mpd", [], ["-t", "700"], 400),
    ("static_5c_full", AK + "TestCases/5c/nomor/5_1d.mpd", [], ["-t", "700"], 400),
    ("static_iop33_full", AK + "TestCasesIOP33/multiplePeriods/2/manifest_multiple_Periods_Add_Remove_AdaptationSet.mpd",
     [], ["-t", "700"], 400),
    ("live_dur", LS + "periods_60/testpic_2s/Manifest.mpd", [], ["-t", "150"], 300),
    ("live_tl", LS + "periods_60/segtimeline_1/testpic_2s/Manifest.mpd", [], ["-t", "150"], 300),
    ("live_tlnr", LS + "periods_60/segtimelinenr_1/testpic_2s/Manifest.mpd", [], ["-t", "150"], 300),
    ("so_tl", PROXY + "tsbd_300/periods_60/segtimeline_1/testpic_2s/Manifest.mpd", [], ["-t", "330"], 400),
    ("so_dur", PROXY + "tsbd_300/periods_60/testpic_2s/Manifest.mpd", [], ["-t", "330"], 400),
    ("so_tl_seek200", PROXY + "tsbd_300/periods_60/segtimeline_1/testpic_2s/Manifest.mpd", ["-copyts"], ["-t", "30"], 300),
    ("so_dur_seek200", PROXY + "tsbd_300/periods_60/testpic_2s/Manifest.mpd", ["-copyts"], ["-t", "30"], 300),
]
SEEK = {"static_5a_seek300": "300", "static_5a_seek240": "240",
        "so_tl_seek200": "200", "so_dur_seek200": "200"}


class Proxy(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if not self.path.startswith("/ls/"):
            self.send_error(404)
            return
        url = LS + self.path[4:]
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                body, code, ctype = r.read(), r.status, r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            body, code, ctype = e.read(), e.code, e.headers.get("Content-Type", "")
        except Exception as e:  # noqa: BLE001 - any failure is a 502 for ffmpeg
            body, code, ctype = str(e).encode(), 502, "text/plain"
        if self.path.split("?")[0].endswith(".mpd") and code == 200:
            body = body.replace(b"<MPD ", b'<MPD startover="1" ', 1)
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def parse_framecrc(path):
    tbs, streams = {}, {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"#tb (\d+): (\d+)/(\d+)", line)
            if m:
                tbs[int(m.group(1))] = int(m.group(2)) / int(m.group(3))
                continue
            if line.startswith("#") or not line.strip():
                continue
            parts = [p.strip() for p in line.split(",")]
            if len(parts) < 5:
                continue
            idx, dts, pts, dur = int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3])
            streams.setdefault(idx, []).append((dts, pts, dur))
    res = {}
    for idx, pk in streams.items():
        tb = tbs.get(idx, 1.0)
        dts = [p[0] * tb for p in pk]
        pts = [p[1] * tb for p in pk]
        back = sum(1 for a, b in zip(dts, dts[1:]) if b < a)
        gaps = [b - a for a, b in zip(dts, dts[1:])]
        big = [(round(dts[i], 3), round(g, 3)) for i, g in enumerate(gaps) if g > 1.0]
        res[idx] = {
            "packets": len(pk),
            "first_pts": round(min(pts), 3),
            "last_pts": round(max(pts), 3),
            "span": round(max(pts) - min(pts), 3),
            "dts_back": back,
            "max_gap": round(max(gaps), 3) if gaps else 0,
            "gaps_over_1s": big[:10],
        }
    return res


def run(test):
    name, url, iopts, oopts, wall = test
    out = os.path.join(OUT, name + ".framecrc")
    log = os.path.join(OUT, name + ".log")
    cmd = [FF, "-hide_banner", "-nostdin", "-loglevel", "verbose"] + iopts
    if name in SEEK:
        cmd += ["-ss", SEEK[name]]
    cmd += ["-i", url, "-map", "0:v:0?", "-map", "0:a:0?", "-c", "copy"] + oopts + ["-f", "framecrc", "-y", out]
    t0 = time.time()
    with open(log, "w", encoding="utf-8") as lf:
        lf.write(" ".join(cmd) + "\n")
        lf.flush()
        try:
            rc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=lf, timeout=wall).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    wall_used = round(time.time() - t0, 1)
    text = open(log, encoding="utf-8", errors="replace").read()
    result = {
        "name": name, "rc": rc, "wall": wall_used,
        "next_period": len(re.findall(r"next period from", text)),
        "new_period_single": len(re.findall(r"new period from", text)),
        "pto_mismatch": len(re.findall(r"does not match its presentationTimeOffset", text)),
        "open_fail": len(re.findall(r"Failed to open fragment|Live fragment open failed", text)),
        "errors": len(re.findall(r"\] (?:Error|error)", text)),
        "periods": re.findall(r"(\d+ periods, starting in the one from -?\d+ ms|manifest with \d+ periods)", text)[:2],
        "seek": re.findall(r"seek to -?\d+ ms in the period from -?\d+ ms", text)[:4],
        "streams": {},
    }
    if os.path.exists(out):
        try:
            result["streams"] = parse_framecrc(out)
        except Exception as e:  # noqa: BLE001
            result["parse_error"] = str(e)
    return result


def main():
    srv = Server(("127.0.0.1", 8099), Proxy)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    results = [None] * len(TESTS)

    def worker(i):
        results[i] = run(TESTS[i])

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(len(TESTS))]
    for th in threads:
        th.start()
        time.sleep(2)
    for th in threads:
        th.join()
    with open(os.path.join(OUT, "summary.json"), "w") as f:
        json.dump(results, f, indent=1)
    print("==== %s" % LABEL)
    for r in results:
        print("%-20s rc=%-7s wall=%-6s next=%d single=%d pto=%d openfail=%d err=%d %s %s" % (
            r["name"], r["rc"], r["wall"], r["next_period"], r["new_period_single"], r["pto_mismatch"],
            r["open_fail"], r["errors"], r["periods"], r["seek"]))
        for idx, st in sorted(r["streams"].items()):
            print("    stream %d: %s" % (idx, json.dumps(st)))
    srv.shutdown()


main()
