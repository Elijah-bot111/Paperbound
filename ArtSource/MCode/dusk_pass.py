"""重建黄昏天空材质。远山与树木的摆放由各自的装配脚本负责。"""
import sys
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'ArtSource'/'Mill'))
from island_sky import build
build('/Game/Mill/Tripo',False)
u.log('DUSK_PASS_READY')
