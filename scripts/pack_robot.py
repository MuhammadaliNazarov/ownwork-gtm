"""Join the rendered mascot poses into one sprite sheet. Usage: python3 scripts/pack_robot.py <posedir>

Frame order is the order ownwork.js expects: left, front, right, up, blink, happy.
"""
import sys
from pathlib import Path

from PIL import Image

ORDER = ['left', 'front', 'right', 'up', 'blink', 'happy']
SIZE = 192
OUT = Path(__file__).resolve().parents[1] / 'site' / 'assets' / 'robot.webp'

sheet = Image.new('RGBA', (SIZE * len(ORDER), SIZE))
for index, name in enumerate(ORDER):
    pose = Image.open(Path(sys.argv[1]) / f'{name}.png').resize((SIZE, SIZE), Image.LANCZOS)
    sheet.paste(pose, (index * SIZE, 0))
sheet.save(OUT, 'WEBP', quality=86, method=6)
print(f'wrote {OUT} ({OUT.stat().st_size} bytes)')
