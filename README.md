# The Meridian Gate

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/QGYB/makefun-astral-age/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/QGYB/makefun-astral-age/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

An original one-minute pilot about a hooded traveller who crosses a stellar gate and brings a piece of its light back.

## Why this line works

The opening render showed that the planet's cyan and rose reflections were easy to distinguish from the blue-magenta cloud bank. The cloak's original outline was thin against the foreground, so I widened the hood and shoulder rim lights before the full render. The ringed planet establishes a place to return to, and the gate's geometry passes from monumental architecture to a light the traveller can hold.

In the finished contact sheet, that stronger rim kept the traveller legible in both planet shots. The full-resolution checks showed distinct reflection bands on the icosahedron and monolith, and the close-up held the gold ticks around the orb against the shadowed cloak. At sheet size the smaller glyph strokes are subtle, while the concentric rings still connect the gate, portal and orb across shots.

## Run

With Python 3, NumPy, Pillow and ffmpeg installed, run `python3 generate_video.py` to make `video.mp4`. For a single opening preview, pass `--test-frame /tmp/meridian-opening.png`.

Build the contest sheet from the finished MP4 with the kit's extraction commands.

```sh
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
```

If the JPEG exceeds 1 MiB, repeat the tile command with `-q:v 8`. Remove the eight temporary stills after tiling. Run `MAKEFUN_OUTPUT_DIR=/tmp/astral-test-out python3 main.py` to copy the contest sheet to the output directory.
