"""png из shoot.cjs → webp рядом с _generate. python webp.py <папка с png>"""
import sys
from pathlib import Path
from PIL import Image
for f in Path(sys.argv[1]).glob("*.png"):
    Image.open(f).convert("RGB").save(Path(__file__).resolve().parents[1] / f"{f.stem}.webp", quality=84, method=6)
