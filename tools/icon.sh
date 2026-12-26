#!/bin/sh
# Makes icons/ from the render of icon.py (ImageMagick): glow around the bulb, rounded corners, the sizes a desktop asks for.
#   python icon.py render.png 512 1024 && sh tools/icon.sh render.png
set -e
D=$(cd "$(dirname "$0")/.." && pwd); T=$(mktemp -d)
convert "$1" -alpha off -resize 1024x1024 "$T/a.png"
convert "$T/a.png" -level 70%,100% -blur 0x45 "$T/wide.png"
convert "$T/a.png" -level 85%,100% -blur 0x12 "$T/near.png"
convert "$T/a.png" "$T/wide.png" -compose screen -composite "$T/near.png" -compose screen -composite "$T/b.png"
convert -size 1024x1024 xc:none -fill white -draw "roundrectangle 0,0 1023,1023 226,226" "$T/mask.png"
convert "$T/b.png" "$T/mask.png" -alpha off -compose copy_opacity -composite "$T/c.png"
mkdir -p "$D/icons"
for s in 512 256 128 64 48 32; do
    convert "$T/c.png" -resize ${s}x$s -unsharp 0x0.6+0.6+0 -strip "$D/icons/$s.png"
done
rm -r "$T"
