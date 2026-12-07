#!/usr/bin/env bash
# Assemble ASTRAL AGE video.mp4 from procedural stills + synth pad audio.
# 8 scenes x 6.75s, 0.75s crossfades -> 48.75s total, 1080x1920 H.264 + AAC.
set -euo pipefail
cd "$(dirname "$0")"
DUR=48.75

# 1. Per-scene clips: slow drift (upscaled 1240x2205, crop window wanders)
i=0
for s in stills/scene-*.png; do
  case $((i % 4)) in
    0) X="(1240-1080)*(1-n/202)"; Y="(2205-1920)*n/202" ;;
    1) X="(1240-1080)*n/202";      Y="(2205-1920)*(1-n/202)" ;;
    2) X="(1240-1080)*n/202";      Y="(2205-1920)*n/202" ;;
    *) X="(1240-1080)*(1-n/202)"; Y="(2205-1920)*(1-n/202)" ;;
  esac
  ffmpeg -v error -y -loop 1 -framerate 30 -t 6.75 -i "$s" \
    -vf "scale=1240:2205,crop=1080:1920:x='$X':y='$Y',format=yuv420p" \
    -c:v libx264 -preset medium -crf 20 -r 30 "clips/c$i.mp4"
  i=$((i+1))
done

# 2. Synth pad audio: layered sines (Am9) + slow tremolo + pink-noise shimmer
ffmpeg -v error -y -f lavfi -i "sine=frequency=55:duration=$DUR" \
  -f lavfi -i "sine=frequency=110:duration=$DUR" \
  -f lavfi -i "sine=frequency=164.81:duration=$DUR" \
  -f lavfi -i "sine=frequency=220:duration=$DUR" \
  -f lavfi -i "sine=frequency=261.63:duration=$DUR" \
  -f lavfi -i "sine=frequency=329.63:duration=$DUR" \
  -f lavfi -i "anoisesrc=color=pink:duration=$DUR" \
  -filter_complex "\
[0]volume=0.30,tremolo=f=0.10:d=0.5[a0];\
[1]volume=0.22,tremolo=f=0.12:d=0.5[a1];\
[2]volume=0.18,tremolo=f=0.15:d=0.5[a2];\
[3]volume=0.15,tremolo=f=0.18:d=0.5[a3];\
[4]volume=0.12,tremolo=f=0.20:d=0.5[a4];\
[5]volume=0.10,tremolo=f=0.11:d=0.5[a5];\
[6]lowpass=f=900,volume=0.05[a6];\
[a0][a1][a2][a3][a4][a5][a6]amix=inputs=7:normalize=0,afade=t=in:st=0:d=2.5,afade=t=out:st=46.25:d=2.5,volume=0.55[aout]" \
  -map "[aout]" -c:a aac -b:a 128k audio.m4a

# 3. Crossfade chain + mux audio
ffmpeg -v error -y \
  -i clips/c0.mp4 -i clips/c1.mp4 -i clips/c2.mp4 -i clips/c3.mp4 \
  -i clips/c4.mp4 -i clips/c5.mp4 -i clips/c6.mp4 -i clips/c7.mp4 -i audio.m4a \
  -filter_complex "\
[0][1]xfade=transition=fade:duration=0.75:offset=6.0[x1];\
[x1][2]xfade=transition=fade:duration=0.75:offset=12.0[x2];\
[x2][3]xfade=transition=fade:duration=0.75:offset=18.0[x3];\
[x3][4]xfade=transition=fade:duration=0.75:offset=24.0[x4];\
[x4][5]xfade=transition=fade:duration=0.75:offset=30.0[x5];\
[x5][6]xfade=transition=fade:duration=0.75:offset=36.0[x6];\
[x6][7]xfade=transition=fade:duration=0.75:offset=42.0[v]" \
  -map "[v]" -map 8:a -c:v libx264 -preset medium -crf 20 -c:a copy \
  -movflags +faststart video.mp4

ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_type,codec_name,width,height -of default=noprint_wrappers=1 video.mp4
ls -la video.mp4
