set -eu
cd "$X/folds"
export PYTHONPATH="$X"
for i in 0 1; do
  pl=iOS; if [[ "$i" == 1 ]];then pl=Android;fi
  "$PY" -u render.py $i
  "$PY" "$PW/pipeline/tools/finish_clip.py" finish --in $pl/pulse.mov --region top --out $pl/folder_tags.mp4 --frames 210 --seam force --allow-seam --preset fast --crf 12
  cp -c $pl/folder_tags.mp4 "$X"/render/$pl/
done
