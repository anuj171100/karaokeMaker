from pathlib import Path
from export.muxer import mux_karaoke
mux_karaoke(
    frames_dir=Path('resources/output/animation_frames/ambarsariya4'),
    audio_path=Path('resources/stems/Ambarsariya (Lyrical) Fukrey ｜ Sona Mohapatra ｜ Pulkit Samrat, Priya Anand ｜ Ram Sampath/instrumental.wav'),
    output_path=Path('resources/output/ambarsariya_final.mp4'),
    fps=30,
)
print('Done:', Path('resources/output/ambarsariya_final.mp4'))
