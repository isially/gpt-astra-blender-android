from pathlib import Path
from PIL import Image, ImageFilter, ImageCms
import hashlib, json
import numpy as np
import cv2 as cv
import os

root = Path(__file__).resolve().parents[1]
os.chdir(root)
Path("预览").mkdir(exist_ok=True)
title = "GPT-6.3 Astra × Blender｜科幻机器人装配动画展示"
ref = Path("送审") / (title + "_16比9.jpg")
data = json.loads(Path("排版/送审数据.json").read_text(encoding="utf-8"))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


assert sha(ref) == data[ref.as_posix()]["sha256"]
hi = Image.open(ref)
hi.load()
assert hi.size == (3840, 2160)
srgb = hi.info["icc_profile"]
ex = hi.getexif()


def save(a, filename, w):
    path = Path("送审") / (title + "_" + filename + ".png")
    a.save(path, icc_profile=srgb, exif=ex)
    with Image.open(path) as check:
        check.load()
        assert np.array_equal(np.asarray(check), np.asarray(a))
    a.resize((w, 3 * w // 4), Image.Resampling.LANCZOS).save(
        "预览/" + filename + ".jpg", quality=94, subsampling=0, icc_profile=srgb
    )
    return path
