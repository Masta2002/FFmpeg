#!/bin/sh
# Applies a patch series of this archive on an FFmpeg tag in a throw-away
# worktree and compares the result with a reference branch.
#
# usage: tools/check_series.sh <ffmpeg repo> <version dir> <tag> [reference ref] [--extras] [--keep-going]
#   tools/check_series.sh ~/FFmpeg 9.0.3 n9.0.3 oe-alliance/release/9.0-oe
#   tools/check_series.sh ~/FFmpeg 9.0.3 n9.0.3 skyjet/release/9.0-patched --extras
#   tools/check_series.sh ~/FFmpeg 9.0.3 n9.1 --keep-going
# --keep-going skips a patch that does not apply and goes on with the next
# one (a later patch may then fail only because it builds on a skipped one);
# it lists all patches that did not apply. Without a reference ref the
# series is only applied.
set -e
repo=$1
dir=$(cd "$(dirname "$0")/.." && pwd)/$2
tag=$3
shift 3
ref=
extras=
keep=
for a in "$@"; do
    case "$a" in
    --extras) extras=1 ;;
    --keep-going) keep=1 ;;
    *) ref=$a ;;
    esac
done
wt=$(mktemp -d)/check
list=$(mktemp)
failed=$(mktemp)
git -C "$repo" worktree add -q --detach "$wt" "$tag"
trap 'git -C "$repo" worktree remove --force "$wt"; rm -f "$list" "$failed"' EXIT
sed "s|^|$dir/|" "$dir/series" > "$list"
[ -n "$extras" ] && ls "$dir"/extra-skyjet/*.patch >> "$list"
n=0
while IFS= read -r p; do
    [ -n "$p" ] || continue
    if git -C "$wt" -c user.name=check -c user.email=check@invalid am -q --3way --keep-non-patch "$p" > /dev/null 2>&1; then
        n=$((n + 1))
        continue
    fi
    git -C "$wt" am --abort > /dev/null 2>&1 || true
    echo "DOES NOT APPLY: $(basename "$p")"
    echo "$p" >> "$failed"
    [ -n "$keep" ] || exit 1
done < "$list"
echo "applied $n patches on $tag, $(wc -l < "$failed") did not apply"
[ -s "$failed" ] && exit 1
if [ -n "$ref" ]; then
    if git -C "$wt" diff --quiet HEAD "$ref"; then
        echo "identical with $ref"
    else
        echo "DIFFERS from $ref:"
        git -C "$wt" diff --stat HEAD "$ref"
        exit 1
    fi
fi
