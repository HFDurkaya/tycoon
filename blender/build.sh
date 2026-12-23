#!/bin/sh
# Rebuilds the files in client/assets with Blender, one theme after another. The
# pictures for the theme picker (thumb.webp) are screenshots and stay as they are.
# Name the themes to build only those: npm run assets -- dunes
# Needs Blender on the PATH, and Python with Pillow and NumPy.
cd "$(dirname "$0")/.." || exit 1

render() {
  blender -b --factory-startup --python-exit-code 1 -P "blender/$1.py" -- "$2" > "$logs/$1-$2.log" 2>&1 \
    || { echo "$THEME: $1 ($2) failed, see $logs/$1-$2.log"; exit 1; }
}
portraits_and_cards() {
  render figures portraits0 & a=$!
  render figures portraits1 & b=$!
  wait $a && wait $b && render cards final && python3 blender/pack.py cards
}

for THEME in ${@:-neon dunes heist casino pastel}; do
  export THEME
  logs=".cache/$THEME"
  mkdir -p "$logs" "client/assets/$THEME"
  portraits_and_cards & a=$!
  render figures export & b=$!
  (render stage final && python3 blender/pack.py lights) & c=$!
  (render sky final && python3 blender/pack.py sky) & d=$!
  wait $a && wait $b && wait $c && wait $d && echo "$THEME rebuilt in client/assets/$THEME" || exit 1
done
