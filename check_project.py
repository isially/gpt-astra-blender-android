"""Check the self-contained study and the edit data without loading any movie."""

import json
from pathlib import Path
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parent
study = root / "制作"
parts = json.loads((study / "parts.json").read_text())
shots = json.loads((study / "cuts.json").read_text())
assert len(parts) == 66 and sum(p[3] for p in parts) == 346002
assert len(shots) == 22 and all(a[0] < b[0] for a, b in zip(shots, shots[1:]))
assert all(0 <= item[1] < item[2] <= 49 for item in parts)
assert (study / "assembly-study.blend").stat().st_size > 1000000
for name in "arm case chest crown number pauldron stripe".split():
    with Image.open(study / (name + ".png")) as tex:
        assert tex.mode == "RGBA" and tex.size == (1024, 1024)
        tex.verify()
print("Assembly study: 66 groups, 22 shots, seven decal maps")
for name, count in (("chest", 319), ("helmet", 336), ("torso_final", 291)):
    with np.load(root / "精修" / "track" / (name + ".npz"), allow_pickle=False) as data:
        assert len(data.files) == count
        assert all(m.shape == (3, 3) and np.isfinite(m).all() for m in data.values())
        if name == "helmet":
            assert all(str(i) in data.files for i in range(1470, 1494))
        print(f"{name}: {count} transforms")
for folder in [study, root / "精修", root / "精修" / "片头修订", root / "海报设计" / "排版"]:
    for script in folder.glob("*.py"):
        compile(script.read_text(encoding="utf-8-sig"), str(script), "exec")
print("Syntax and data checks passed")
