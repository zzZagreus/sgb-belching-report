from pathlib import Path
import subprocess,sys
MODEL_ROOT=Path(__file__).resolve().parents[1]
ROOT=MODEL_ROOT/'work'/'encoded';ROOT.mkdir(parents=True,exist_ok=True)
mode=sys.argv[1]
frames=MODEL_ROOT/'work'/'frames'/mode
for i in range(1,73):
    p=frames/f'{i:04d}.png'
    if not p.is_file():raise SystemExit(f'缺帧：{p}')
mp4=ROOT/f'{mode}.mp4';gif=ROOT/f'{mode}.gif'
subprocess.run(['ffmpeg','-y','-framerate','24','-start_number','1','-i',str(frames/'%04d.png'),'-frames:v','72','-c:v','libx264','-preset','slow','-crf','17','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(mp4)],check=True)
subprocess.run(['ffmpeg','-y','-framerate','24','-start_number','1','-i',str(frames/'%04d.png'),'-frames:v','72','-filter_complex','[0:v]split[a][b];[a]palettegen=max_colors=192:stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle','-loop','0',str(gif)],check=True)
print('ENCODED',mode,mp4.stat().st_size,gif.stat().st_size)
