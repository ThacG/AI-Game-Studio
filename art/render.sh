set -eu
frames=$(mktemp -d)
trap 'rm -r "$frames"' EXIT
mkdir -p assets
node art/draw.js "$frames"
for name in welcome farewell; do
 ffmpeg -loglevel error -y -framerate 14 -i "$frames/$name%02d.svg" -filter_complex 'scale=512:256:flags=lanczos,split[a][b];[a]palettegen=max_colors=136[p];[b][p]paletteuse=dither=none' -loop 0 "assets/$name.gif"
done
