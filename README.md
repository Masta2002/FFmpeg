# FFmpeg patch archive (enigma2 receivers)

The FFmpeg that OE-Alliance images build (`oe-alliance/FFmpeg`, branch
`release/9.0-oe`) carries over a hundred commits on top of the FFmpeg release
tag. They came from the OE-A recipe patches, skyjet18/FFmpeg
`release/*-patched`, OE-A and other enigma2 developers and from us, one fix at
a time, and the FFmpeg release was merged in on top (9.0.3 on 2026-11-28).
That history is hard to carry to the next FFmpeg release.

This branch keeps the same changes as a **patch series per FFmpeg release**:
one patch per topic, in apply order, each with the list of commits it was cut
from. The series gives exactly the tree of the branch it was cut from.

## Layout

```
<version>/series                the patches in apply order
<version>/NNNN-*.patch          git format-patch files (apply with git am)
<version>/extra-skyjet/*.patch  changes of skyjet18/FFmpeg that OE-A does not have
tools/check_series.sh           apply a series on a tag, compare with a branch
tools/build_series.py ...       the scripts that cut the series (see below)
```

## 9.0.3

Cut from `oe-alliance/FFmpeg` `release/9.0-oe` 59f2103b07 over `n9.0.3`
(a700dd0ffd). Checked with `tools/check_series.sh`: the 22 patches on n9.0.3
give a tree identical with release/9.0-oe; with the two extras, identical with
skyjet18/FFmpeg `release/9.0-patched` 20e3d6f7a2 except the two make race
fixes of 0014, which only OE-A has.

As commits: branch `archive/9.0.3-linear` (0823c24b29, the series) and
`archive/9.0.3-skyjet-extras` (1fbe40c1fe, series + extras).

| Patch | Files | + / − | Source commits | Content |
|---|---:|---:|---:|---|
| 0001-makefile-add-demux-header | 1 | 1 / 0 | OE-A | install demux.h |
| 0002-fix-mpegts | 1 | 2 / 0 | OE-A | |
| 0003-allow-to-choose-rtmp-impl-at-runtime | 4 | 34 / 36 | OE-A | |
| 0004-hls-replace-key-uri | 1 | 15 / 1 | OE-A | extended in 0020 |
| 0005-mips64-cpu-detection | 1 | 0 / 7 | OE-A | |
| 0006-optimize-aac | 2 | 2 / 2 | OE-A | |
| 0007-increase-buffer-size | 1 | 4 / 5 | OE-A | larger IO buffer |
| 0008-recheck-discard-flags | 1 | 4 / 2 | OE-A | restriction lifted again in 0020 (b8eb055885) |
| 0009-ffmpeg-fix-edit-list-parsing | 1 | 2 / 0 | OE-A | |
| 0010-rtsp | 1 | 24 / 2 | OE-A (was 0011) | |
| 0011-dxva2 | 7 | 24 / 7 | OE-A (was 0012) | |
| 0012-add-av_stream_get_first_dts-for-chromium | 2 | 11 / 0 | OE-A (was 0013) | |
| 0013-ac4-decoder | 10 | 8516 / 12 | OE-A (ffmpeg_ac4.patch) | AC-4 decoder, not in upstream FFmpeg |
| 0014-build-mips-isa-and-make-races | 3 | 9 / 3 | 3 | MIPS32 R5/R6 check; make race fixes |
| 0015-avformat-http-tls-options-for-nested-requests | 3 | 83 / 2 | 3 | tls_verify, ca/cert/key files and low_speed_limit reach segment requests |
| 0016-avformat-mov-cenc-keys | 5 | 493 / 14 | 6 | CENC keys per KID, key URL requests, retries, keys not logged |
| 0017-avformat-mpegts | 9 | 784 / 3 | 3 | ATSC E-AC-3 without probing, stream id side data, optional AAC dejitter in the muxer |
| 0018-avformat-webvtt-subtitles | 2 | 80 / 5 | 4 | WebVTT STYLE/REGION, X-TIMESTAMP-MAP, fake last cue, subtitle search after seek |
| 0019-avformat-dashdec | 7 | 3391 / 162 | 42 | live windows, seeks, several Periods, CENC keys from the MPD, subtitles, byte ranges |
| 0020-avformat-hls | 15 | 3906 / 149 | 37 | EXT-X-DISCONTINUITY, EVENT playlists, rendition switching, CENC, keys, subtitles on demand, SSAI |
| 0021-avcodec-ac4dec-robustness | 2 | 364 / 42 | 13 | fuzzing/robustness fixes for 0013 |
| 0022-fftools-stream-selection | 19 | 451 / 4 | 4 | stream specifiers by codec, resolution and bandwidth map selectors |
| extra-skyjet/0001-disable-tls-verification-by-default | 1 | | skyjet 435a816081 | **changes a default**: no TLS certificate check |
| extra-skyjet/0002-fixed-tests-after-disabling-tls-verify-globaly | 1 | | skyjet 20e3d6f7a2 | tests for 0001 |

Each topic patch (0014-0022) lists its source commits in its message. A
commit that touched files of several topics (CENC keys, tests) is listed in
each of them, marked with `*`.

The topics are cut by file: a patch takes the state its files have in
release/9.0-oe. Only `configure`, `doc/demuxers.texi`, `libavformat/Makefile`
and `tests/fate/libavformat.mak` are shared; they are split by hunk (texi
section) or line. A patch may use something an earlier patch of the series
adds, so apply the series in order; the tests of 0019/0020 also cover CENC of
0016.

### Known changes of default behaviour

Not a complete review; what is known:

- 0007: larger default IO buffer.
- 0019: DASH timestamps start at 0 (exteplayer3 relies on it).
- 0020: discontinuity handling only for playlists with `#EXT-X-DISCONTINUITY`;
  playlists without the tag were shown to give the same packets as stock.
- extra-skyjet 0001: TLS certificate verification off by default.

### Overlap with upstream

FFmpeg 9.0.3 itself brought DASH/HLS fixes into the same code, among them:

- 2ae73fddfe dashdec: return EOF when a byte-range segment is exhausted
  (the hang our 80449c6bb1 also fixed)
- 910cf68ba2 dashdec: pace fragment-open retries (same place as 0f36e301c8)
- a8b3aaa42f dashdec: keep timeline position in ticks on manifest refresh
  (compare 6ad7f085eb)
- 00603ad2ee dashdec: do not seek before the first segment (compare cc6d9cc012)
- 04770dccb0 hls: accept EXT-X-START in Master Playlists (compare 91748d10cb)
- 2120a1d626 hls: byte-range segments after the first one

At the next release, check for each source commit whether upstream now does
the same and drop it from the topic then.

Own commits that look fit for upstream FFmpeg (small bug fixes; to be checked
against FFmpeg master first): 1cf136ed70, 474c933f90, bd93834617 (dashdec),
b92a73fef5 (keys not logged), 91748d10cb, a84e0ef2bb, c451bd8599 (hls),
6e8d4987cc, 6112025949 (TLS options for segment requests).

### Dry run on n9.1

`tools/check_series.sh <repo> 9.0.3 n9.1 --keep-going` (2026-12-21): 16 of
the 22 patches apply as they are (0001-0013, 0018, 0021, 0022). Not applying:
0014 (the make race fix is upstream in 9.1 as 9579983197), 0015, 0016, 0017,
0019, 0020.

## Moving to the next FFmpeg release

1. `tools/check_series.sh <repo> <old version> <new tag> --keep-going` lists
   the patches that need work.
2. Branch from the new tag, `git am --3way` the series; at a patch that does
   not apply, resolve it (its message lists the source commits, `git show`
   them in a clone with release/9.0-oe), drop what upstream now does, and
   `git am --continue`.
3. Build, run FATE and the tests of the series (`tests/hls_http.py`,
   `tests/dash_http.py`, `tests/ac4dec.py`, `make fate-hls-* fate-dash-*`).
4. Export the new series into `<new version>/` (`git format-patch -N
   --full-index` per commit, file names as here) with a new `series` file,
   and note here what changed.

## How the 9.0.3 series was cut

```
# worktree on n9.0.3 + the 13 OE-A base commits of release/9.0-oe (cherry-picked)
python tools/build_series.py <worktree> <base commit> oe-alliance/release/9.0-oe > report.json
python tools/sources.py <worktree> oe-alliance/release/9.0-oe report.json sources.json
python tools/reword.py <worktree> <base commit> oe-alliance/release/9.0-oe report.json sources.json
python tools/export.py <worktree> n9.0.3 <series branch> <extras branch> <archive dir> 9.0.3 report_final.json sources.json
```

The file to topic assignment is in `GROUPS` of `build_series.py`;
`build_series.py` stops when a changed file has no topic and checks that the
last patch gives the tree of the source branch.
