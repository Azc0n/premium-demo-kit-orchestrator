#!/bin/bash
set -euo pipefail
ROOT=$W
port=$1;mode=$2;scale=$3;shift 3
export W="$ROOT/bench/$mode"
mkdir -p "$W"/{logs,clips,mp4,tmp}
cp -c "$ROOT"/*.py "$ROOT"/{capture.sh,gallery.sh,recipes.json} "$W/"
source "$P/pipeline/tools/env.sh"
export PATH="$P/pipeline/.venv/bin:$PATH"
cd "$W"
for job in "$@";do
 f=${job%:*};t=${job#*:};if [[ "$t" == "$f" ]];then t='';fi
 if [[ ! -d clips/$f ]];then cp -Rc "$ROOT/clips/$f" clips/;fi
 stem="$f.android.en$t"
 if [[ -f clips/$f/out/$stem.raw.webm ]];then echo "Refusing overwrite $mode/$job";continue;fi
 python3 - "$f" "$scale" <<'PY'
from pathlib import Path
import sys,json
d=Path('clips')/sys.argv[1]
if True:
 for f in d.glob('profile*android*.json'):
  p=json.loads(f.read_text());p['traceVisualClock']=True
  if sys.argv[2]!='auto':p.setdefault('capture',{})['timeScale']=float(sys.argv[2])
  f.write_text(json.dumps(p,ensure_ascii=False,indent=2))
PY
 if [[ "$f" = wallpapers || "$f" = todo ]];then W="$ROOT" bash "$ROOT/gallery.sh" "$port" >logs/gal.txt;fi
 if [[ "$f" = effects || "$f" = todo || "$f" = wallpapers ]];then
  # Match the recorded physical viewport. The display override is limited to the temporary AVD.
  [ "$(adb -s emulator-$port emu avd name | head -1 | tr -d '\r')" = pixel-paywall ]
  if [ "$f" != effects ];then adb -s emulator-$port shell wm size 1206x1810;else adb -s emulator-$port shell wm size 1206x2262;fi
  trap 'adb -s emulator-$port shell wm size reset || true' EXIT
  sleep 1
 fi
 error=""
 bash capture.sh "$port" "$job" || error="$job"
 if [[ "$f" = effects || "$f" = todo || "$f" = wallpapers ]];then adb -s emulator-$port shell wm size reset;trap - EXIT;fi
 if [[ -n "$error" ]];then echo "FAILED $job";continue;fi
 adb -s emulator-$port logcat -d -s DemoClock DemoArtwork >logs/$stem.clock.log
 if [[ "$scale" = 1 ]];then echo "$job control 1x";continue;fi
 ( bash "$ROOT/render.sh" "$job" || echo "render failed $job" ) &
done
wait
