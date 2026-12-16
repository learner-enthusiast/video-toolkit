# The plate

For `pipeline/hindi-twin.md`, H2.

`public/main.mp4` is the Hindi cut, **already cut, held and sped**: `Head` plays it from frame 0 at rate 1, never sought by `srcIn`. From the twin's `work/`, on the graded 30 fps copy (redo after any re-cut):
```
sed 's/scale=720:1280/scale=1080:1920/' scripts/preview.fg > scripts/picture.fg
gpu-run ffmpeg -nostdin -v error -y -i <graded.mp4> -filter_complex_script scripts/picture.fg -map '[vout]' -c:v h264_nvenc -cq 17 -b:v 0 -g 15 -pix_fmt yuv420p -an remotion/public/main.mp4
ffmpeg -nostdin -v error -y -sseof -1 -i remotion/public/main.mp4 -update 1 remotion/public/main_last.png
```
`main_last.png` is the end hold. `HeadVideo` seeks by `srcIn` at rate `k`: before any still or render, and after each `build_timeline.py`, run `vt-python tools/twin/plate_timeline.py <twin>` (toolkit root), then `map_cues.py`.
