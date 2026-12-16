#!/bin/bash
# rec_guard.sh <logfile> <stale-seconds> -- <command...>
# Runs a recorder; kills it and exits 90 if the emulator dies, 91 if the log stays silent too long.
log="$1"; stale="$2"; shift 3
"$@" > "$log" 2>&1 &
pid=$!
while kill -0 $pid 2>/dev/null; do
  sleep 10
  if ! pgrep -f "avd pixel-paywall" >/dev/null; then
    echo "GUARD: emulator process gone at $(date +%H:%M:%S)" | tee -a "$log"
    pkill -TERM -P $pid; kill $pid; pkill -f "adb -s emulator-5560 logcat"; exit 90
  fi
  age=$(( $(date +%s) - $(stat -f %m "$log") ))
  if [ "$age" -gt "$stale" ]; then
    echo "GUARD: log silent for ${age}s at $(date +%H:%M:%S)" | tee -a "$log"
    pkill -TERM -P $pid; kill $pid; pkill -f "adb -s emulator-5560 logcat"; exit 91
  fi
done
wait $pid; rc=$?; echo "exit $rc" | tee -a "$log"; exit $rc
