#!/bin/sh
# Makes icons/ from the render of icon.py (ImageMagick): the shadow every icon on the dock stands on, a glow around the bulb, the sizes.
#   python icon.py render.png 512 1024 && sh tools/icon.sh render.png
set -e
D=$(cd "$(dirname "$0")/.." && pwd); T=$(mktemp -d)
convert "$1" -resize 1024x1024 "$T/a.png"
# the shadow is that of drive-harddisk.svg: an ellipse at 128, 222
convert -size 1024x1024 xc:none -fill 'rgba(0,0,0,0.26)' -draw 'ellipse 512,886 390,34 0,360' -blur 0x24 "$T/shadow.png"
convert "$T/a.png" -background black -alpha remove -level 78%,100% -blur 0x26 "$T/glow.png"
convert "$T/a.png" -alpha extract "$T/mask.png"
convert "$T/a.png" -background black -alpha remove "$T/glow.png" -compose screen -composite \
    "$T/mask.png" -alpha off -colorspace sRGB -compose copy_opacity -composite "$T/b.png"
convert "$T/b.png" "$T/shadow.png" -compose dst-over -composite "$T/c.png"
mkdir -p "$D/icons"
for s in 512 256 128 64 48 32; do
    convert "$T/c.png" -resize ${s}x$s -unsharp 0x0.6+0.5+0 -strip -define png:color-type=6 "$D/icons/$s.png"
done
rm -r "$T"
