#!/bin/sh
# Writes the commits of a ported series as patch files of a new version. The
# file names come from the series of the version before, so the branch needs
# the same patches in the same order; the commits after them are the extras.
#
# usage: tools/export_series.sh <ffmpeg repo> <base> <branch> <old version> <new version>
#   tools/export_series.sh ~/FFmpeg e31618adba archive/9.1-skyjet-extras 9.0.3 9.1
# Rename a file by hand (and in the series file) when its content changed.
set -e
repo=$1
base=$2
branch=$3
dir=$(cd "$(dirname "$0")/.." && pwd)
old=$dir/$4
new=$dir/$5
if [ -e "$new" ]; then
    echo "$new exists already" >&2
    exit 1
fi
mkdir -p "$new/extra-skyjet"
cp "$old/series" "$new/series"
n=$(grep -c . "$new/series")
i=0
for c in $(git -C "$repo" rev-list --reverse "$base..$branch"); do
    i=$((i + 1))
    if [ "$i" -le "$n" ]; then
        f=$(sed -n "${i}p" "$new/series")
    else
        slug=$(git -C "$repo" log -1 --format=%s "$c" | tr 'A-Z' 'a-z' | sed 's/[^a-z0-9][^a-z0-9]*/-/g; s/^-//; s/-$//' | cut -c1-60)
        f=$(printf 'extra-skyjet/%04d-%s.patch' "$((i - n))" "$slug")
    fi
    git -C "$repo" format-patch -1 -N --full-index --no-signature --stdout "$c" > "$new/$f"
    echo "$f <- $(git -C "$repo" log -1 --format='%h %s' "$c")"
done
if [ "$i" -lt "$n" ]; then
    echo "only $i commits for $n patches" >&2
    exit 1
fi
