#!/bin/zsh
set -eu
P="${0:A:h}"
R="${P:h:h:h}"
d="$R/.local/create13/gifts/ios"
export PATH="$R/.local/current/pipeline/bin:$R/.venv/bin:$PATH" T="$R/clients/ios"
source="$d/$1"
if [[ "$1" == clean ]]; then cp "$d/script.json" "$d/full.json"; cp "$d/clean.json" "$d/script.json"; trap 'mv "$d/full.json" "$d/script.json"' EXIT; fi
zsh "$R/.local/current/pipeline/review5-ios/record.sh" "$d" --profile "$d/profile.json" --language en --out "$source" --no-install --udid "$2" --qr-assets "$d/qr" >"$d/$1-record.log" 2>&1
python "$R/.local/current/pipeline/review5-ios/post/normalize.py" "$source" --no-retime --allow-bad >"$d/$1-norm.log" 2>&1
mkdir -p "$source/gifts/source"
cd "$source/gifts"
for file in take.json take.raw.mp4 mapping.json autopilot.log taps.json; do ln -s "../../$file" "source/$file"; done
cp "$d/script.json" .
cp ../taps.json current-taps.json
PYTHONPATH="$R/pipeline/review9/studio" python - <<'PY'
import sample8
from pathlib import Path
p=Path('.')
sample8.fit(p)
sample8.encode(p,sample8.read(p/'slots.json'),p/'sample.mp4')
PY
