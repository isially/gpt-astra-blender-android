"""Build a three-shot preview from local, transparent Cycles renders."""

from pathlib import Path

from PIL import Image, ImageOps

root = Path(__file__).resolve().parents[1]
sheet = Image.new("RGB", (1620, 416), "#11161b")
for i, sec in enumerate(("22.5", "27", "45")):
    with Image.open(root / "审片" / f"p{sec}.png") as render:
        crop = ImageOps.fit(render.convert("RGBA"), (536, 416), method=Image.Resampling.LANCZOS)
        sheet.paste(crop, (542 * i, 0), crop)
(root / "docs").mkdir(exist_ok=True)
sheet.save(root / "docs" / "assembly-study.jpg", quality=92, optimize=True, subsampling=0)
