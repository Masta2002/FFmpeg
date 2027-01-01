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
tools/export_series.sh          write the commits of a ported series as a new version
tools/ffmpeg-fate.yml           GitHub workflow: FATE and the tests of the series
tools/build_series.py ...       the scripts that cut the 9.0.3 series (see below)
```

## 9.1

The current series, ported from 9.0.3. Its base is `release/9.1` of FFmpeg at
e31618adba (55 commits after `n9.1`), where skyjet18/FFmpeg
`release/9.1-patched` starts. Checked with `tools/check_series.sh`: the 18
patches and the extras 0001-0010 give a tree identical with that branch
(5dcf2ed17d, 2026-12-31); 0011 comes on top. With the extras 0001-0003 only it is 1faf97022d, the FFmpeg of
the exteplayer3 191 packages. FATE on that state: 6078 of 6079 tests pass,
only `source` fails (licence header of the AC-4 decoder). The tests of the
series pass. Extras 0004-0009 came later: the tests of the series pass with
them, FATE was not run again (0010: the H.264 part of it, on ARM). The test of 0004 needs 0005.

As commits: branch `archive/9.1-linear` (2bd279a0c3, the series) and
`archive/9.1-skyjet-extras` (c338823d5f, series + extras).

The patches are those of 9.0.3 (table below). These changed; the message of
each says how it was ported:

| Patch | What changed for 9.1 |
|---|---|
| 0006-rtsp | context only |
| 0010-build-mips-isa | the make race fixes are upstream (9579983197), only the removal of the MIPS64r6 check is left |
| 0011-avformat-http-tls-options-for-nested-requests | `http_buf_read()` was reworked upstream; `prefer_libcurl` stays in the options of nested requests |
| 0012-avformat-mov-cenc-keys | context only |
| 0013-avformat-mpegts | context only (movenc is an API test in 9.1) |
| 0015-avformat-dashdec | carries three commits of 9.0.3 that 9.1 does not have (910cf68ba2, 5687240bc0, a8b3aaa42f) |
| 0016-avformat-hls | has the 16 hls.c commits of 9.1 that 9.0.3 lacks; four are not taken or limited, so live playlists behave as with 9.0 |
| extra-skyjet/0003-avformat-mov-resolve-sample-kids-from-seig-groups | new: skyjet 27fc5cc0df, key ids from the sample groups of a fragmented MP4 |
| extra-skyjet/0004-avformat-dashdec-update-cenc-metadata-when-loading-periods | new: skyjet 094971146e, PSSH, default key id and keys of the manifest follow the active Period |
| extra-skyjet/0005-tests-dash-http-the-manifest-with-periods-needs-a-dash-profi | new: skyjet ebcf346dc0, test only |
| extra-skyjet/0006-avformat-dashdec-reconcile-streams-across-dash-periods | new: skyjet 322a227732, Periods with other codecs or tracks |
| extra-skyjet/0007-avformat-dashdec-let-the-demuxer-seek-in-the-only-file-of-a | new: skyjet b209e96f24, a SegmentList with one file |
| extra-skyjet/0008-avformat-dashdec-fix-two-live-multi-period-failures-at-adver | new: skyjet 6f8067e9d8, live DASH, audio and playback at advert breaks (OE-A has it as recipe patch dash-period-audio.patch) |
| extra-skyjet/0009-tests-dash-a-live-presentation-with-an-advert-break | new: skyjet 9fca7d42e0, tests for 0008 |
| extra-skyjet/0010-arm-h-264-motion-compensation-with-9-and-10-bits-by-neon | new: skyjet 5dcf2ed17d, OE-A c88f5cae9d (`release/9.0-oe`). Only built when the compiler has NEON switched on by default (`HAVE_INTRINSICS_NEON`) |
| extra-skyjet/0011-avformat-dashdec-option-to-open-only-the-selected-representa | new, not at skyjet: option `dash_open_on_demand`, off by default (OE-A has it as recipe patch dash-open-on-demand.patch, core c9deb67d2b). Branch `feature/dash-open-on-demand` of this repository |

OE-A `release/9.0-oe` has 0003-0007 since 2026-12-29 (ee458eb2fd). 0004-0009 and 0011
change the files of 0015: put them into 0015 at the next port. 0010 stays a
patch of its own. 0001 and 0002 are a choice of skyjet18/FFmpeg.

### Dry run on newer FFmpeg (2026-12-25)

- `release/9.1` 6e8d120833 (4 commits newer): all 21 patches apply.
- `n9.1` itself: 0011 does not apply, it needs 19aaa5e6f0, which came after
  the tag.
- `master` cc6e4b4d1c: 10 of 21 apply. Not applying: 0002, 0003, 0005,
  0011-0016 and the extras 0002 and 0003. A later one can fail only because it
  builds on an earlier one.

With extra 0004, 2026-12-28: `release/9.1` 08fe207199 (12 commits newer than
the base), all 22 patches apply. With extras 0005-0009, 2026-12-29:
`release/9.1` 8cae55430e (13 commits newer), all 27 patches apply. Not repeated
on `n9.1` and `master`.

## 9.0.3

Cut from `oe-alliance/FFmpeg` `release/9.0-oe` 59f2103b07 over `n9.0.3`
(a700dd0ffd). Checked with `tools/check_series.sh`: the 18 patches on n9.0.3
give a tree identical with release/9.0-oe; with the two extras, identical with
skyjet18/FFmpeg `release/9.0-patched` 20e3d6f7a2 except the two make race
fixes of 0010, which only OE-A has.

As commits: branch `archive/9.0.3-linear` (8dee7d4fa4, the series) and
`archive/9.0.3-skyjet-extras` (c4c3044a06, series + extras).

| Patch | Files | + / − | Source commits | Content |
|---|---:|---:|---:|---|
| 0001-makefile-add-demux-header | 1 | 1 / 0 | OE-A 0001 | install demux.h |
| 0002-allow-to-choose-rtmp-impl-at-runtime | 4 | 34 / 36 | OE-A 0003 | |
| 0003-optimize-aac | 2 | 2 / 2 | OE-A 0006 | |
| 0004-increase-buffer-size | 1 | 4 / 5 | OE-A 0007 | IO buffer 32 KiB -> 256 KiB |
| 0005-ffmpeg-fix-edit-list-parsing | 1 | 2 / 0 | OE-A 0009 | comments out a trace log line in mov.c |
| 0006-rtsp | 1 | 24 / 2 | OE-A 0011 | |
| 0007-dxva2 | 7 | 24 / 7 | OE-A 0012 | |
| 0008-add-av_stream_get_first_dts-for-chromium | 2 | 11 / 0 | OE-A 0013 | |
| 0009-ac4-decoder | 10 | 8516 / 12 | OE-A ffmpeg_ac4.patch | AC-4 decoder, not in upstream FFmpeg |
| 0010-build-mips-isa-and-make-races | 3 | 5 / 6 | 4 (with OE-A 0005) | no MIPS64r6 ISA check, MIPS32 R5/R6 check; make race fixes |
| 0011-avformat-http-tls-options-for-nested-requests | 3 | 83 / 2 | 3 | tls_verify, ca/cert/key files and low_speed_limit reach segment requests |
| 0012-avformat-mov-cenc-keys | 5 | 493 / 14 | 6 | CENC keys per KID, key URL requests, retries, keys not logged |
| 0013-avformat-mpegts | 8 | 784 / 1 | 4 (with OE-A 0002) | ATSC E-AC-3 without probing, optional AAC dejitter in the muxer |
| 0014-avformat-webvtt-subtitles | 2 | 80 / 5 | 4 | WebVTT STYLE/REGION, X-TIMESTAMP-MAP, fake last cue, subtitle search after seek |
| 0015-avformat-dashdec | 7 | 3391 / 162 | 42 | live windows, seeks, several Periods, CENC keys from the MPD, subtitles, byte ranges |
| 0016-avformat-hls | 15 | 3911 / 138 | 39 (with OE-A 0004, 0008) | EXT-X-DISCONTINUITY, EVENT playlists, rendition switching, key URI replacement, CENC, keys, subtitles on demand, SSAI |
| 0017-avcodec-ac4dec-robustness | 2 | 364 / 42 | 13 | robustness fixes for 0009 |
| 0018-fftools-stream-selection | 19 | 451 / 4 | 4 | stream specifiers by codec, resolution and bandwidth map selectors |
| extra-skyjet/0001-disable-tls-verification-by-default | 1 | | skyjet 435a816081 | **changes a default**: no TLS certificate check |
| extra-skyjet/0002-fixed-tests-after-disabling-tls-verify-globaly | 1 | | skyjet 20e3d6f7a2 | tests for 0001 |

### The OE-A recipe patches

0001-0009 are the OE-A recipe patches that stand on their own, in their old
order (the old number is in the table). Four others went into the topics:

- OE-A 0002-fix-mpegts commented out the MPEG-TS stream id side data;
  76480da69e exports it again. Both cancel out: they are in no patch
  (listed in 0013 for the record).
- OE-A 0004-hls-replace-key-uri is part of 0016, which extends these options.
- OE-A 0005-mips64-cpu-detection removed the MIPS64 and MIPS32 ISA checks;
  db7e9f8d74 brought the MIPS32 part back. 0010 has what remains: no MIPS64r6
  check.
- OE-A 0008-recheck-discard-flags limited the discard flag check to the first
  packet; b8eb055885 restores the upstream check and adds a reset of a
  playlist that is switched in. 0016 has only the reset.

### Topics

Each topic patch (0010-0018) lists its source commits in its message, with a
note where one is cancelled or partly taken back. A commit that touched files
of several topics (CENC keys, tests) is listed in each of them, marked with
`*`.

The topics are cut by file: a patch takes the state its files have in
release/9.0-oe. Only `configure`, `doc/demuxers.texi`, `libavformat/Makefile`
and `tests/fate/libavformat.mak` are shared; they are split by hunk (texi
section) or line. A patch may use something an earlier patch of the series
adds, so apply the series in order; the tests of 0015/0016 also cover CENC of
0012.

### Known changes of default behaviour

Not a complete review; what is known:

- 0004: larger default IO buffer.
- 0015: DASH timestamps start at 0 (exteplayer3 relies on it).
- 0016: discontinuity handling only for playlists with `#EXT-X-DISCONTINUITY`;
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

`tools/check_series.sh <repo> 9.0.3 n9.1 --keep-going` (2026-12-21): 12 of
the 18 patches apply as they are (0001-0009, 0014, 0017, 0018). Not applying:
0010 (the make race fix is upstream in 9.1 as 9579983197), 0011, 0012, 0013,
0015, 0016.

## Moving to the next FFmpeg release

1. `tools/check_series.sh <repo> <old version> <new tag> --keep-going` lists
   the patches that need work.
2. Branch from the new tag, `git am --3way` the series; at a patch that does
   not apply, resolve it (its message lists the source commits, `git show`
   them in a clone with release/9.0-oe), drop what upstream now does, and
   `git am --continue`.
3. Build, run FATE and the tests of the series (`tests/hls_http.py`,
   `tests/dash_http.py`, `tests/ac4dec.py`, `make fate-hls-* fate-dash-*`).
   `tools/ffmpeg-fate.yml` does this on GitHub: copy it to
   `.github/workflows/` of a repository that runs Actions, set the branch and
   the reference commit in it and push to a branch `ci/...`.
4. Export the new series with `tools/export_series.sh <repo> <base> <branch>
   <old version> <new version>`, run `tools/check_series.sh` on it, push the
   branch as `archive/<version>-linear` and note here what changed.

## How the 9.0.3 series was cut

```
# worktree on n9.0.3 + the OE-A recipe commits of release/9.0-oe that stay
# patches of their own (cherry-picked, see BASE_NAMES in export.py)
python tools/build_series.py <worktree> <base commit> oe-alliance/release/9.0-oe > report.json
python tools/sources.py <worktree> n9.0.3 <base commit> oe-alliance/release/9.0-oe report.json sources.json
python tools/reword.py <worktree> n9.0.3 <base commit> oe-alliance/release/9.0-oe report.json sources.json
python tools/export.py <worktree> n9.0.3 <series branch> <extras branch> <archive dir> 9.0.3 report_final.json sources.json
```

The file to topic assignment is in `GROUPS` of `build_series.py`;
`build_series.py` stops when a changed file has no topic and checks that the
last patch gives the tree of the source branch. The notes on cancelled
commits are in `NOTES` of `sources.py`.
