#!/usr/bin/env bash
# Rebuilds the web fonts, so web and mobile match: Material Icons from Flutter's own
# copy (Apache 2.0), Martel, Mukta and Figtree from mobile/assets/fonts (OFL, licences there).
# Run after adding an icon to core/templatetags/ui.py. Needs uv and Flutter.
set -euo pipefail
cd "$(dirname "$0")"
flutter_fonts="$(dirname "$(readlink -f "$(command -v flutter)")")/cache/artifacts/material_fonts"
app_fonts=../../../mobile/assets/fonts
icons=$(grep -oE '0x[0-9A-F]+' ../../core/templatetags/ui.py | sed 's/0x/U+/' | paste -sd,)
# Latin, punctuation and Devanagari
text="U+20-7E,U+A0-FF,U+900-97F,U+200C,U+200D,U+2013,U+2014,U+2018-201D,U+2026,U+25CC"
subset() { uvx -q --from 'fonttools[woff]' pyftsubset "$1" --flavor=woff2 --layout-features='*' --output-file="$2" --unicodes="$3"; }
subset "$flutter_fonts/MaterialIcons-Regular.otf" icons.woff2 "$icons"
subset "$app_fonts/Martel-Bold.ttf" martel-700.woff2 "$text"
for pair in Regular:400 SemiBold:600 Bold:700; do
  subset "$app_fonts/Mukta-${pair%:*}.ttf" "mukta-${pair#*:}.woff2" "$text"
  subset "$app_fonts/Figtree-${pair%:*}.ttf" "figtree-${pair#*:}.woff2" "$text"
done
