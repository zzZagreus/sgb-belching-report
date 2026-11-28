import sys,runpy
from pathlib import Path
sys.argv=[str(Path(__file__).with_name('render_scene.py')),'--','--mode','1.3_口呼吸']
runpy.run_path(str(Path(__file__).with_name('render_scene.py')),run_name='__main__')
