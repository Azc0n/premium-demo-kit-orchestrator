# Frame audit (legacy Review 5)

For current exports, see [`./render.sh`](../../../../README.md).

Each TSV row represents one frame. The legacy player uses one-based `frame` numbers (press G to jump). Seconds, JSON indices and Python indices start at zero. The columns compare the manual reference (`ref`), Review 4 (`base`) and Review 5 (`new`).

- `luma` measures average brightness, `contrast` the mean absolute Laplacian and `motion` the mean absolute change in brightness from the previous frame.
- `dx` and `dy` track average displacement at 402 points wide, with positive Y down. `speed` uses the larger of the mean displacement magnitude and 75% of the upper quartile of tracked distances. Too few points yield zero.
- `return` flags brief contrast spikes and `hold` flags possible stalls. Inspect each in context, since taps, panels and stickers can trigger both.
- `error_v4` and `error_v5` measure absolute speed differences from the reference. [Summary](summary.tsv) reports `motion_distance` after five-frame smoothing, weighted equally per clip.

Motion analysis uses 288 × 432 luma frames. Decode, timing and loop checks use full resolution. [Frame records](../frame-pass.json) contain the file hashes.
