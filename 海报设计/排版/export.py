from cover import *
from PIL import ImageCms
import json, hashlib

profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def bake(variant, is4, mode="normal"):
    name = {"A": "01_横版", "B": "02_三行", "E": "03_混合", "F": "04_紧凑"}[variant]
    H = 1152 if is4 else 864
    asp = "4比3" if is4 else "16比9"
    size = (2880, 2160) if is4 else (3840, 2160)
    folder = Path("排版") / asp
    folder.mkdir(exist_ok=True)
    b = bg(is4, p.S, folder)
    b.save(folder / "机身印花底图.png", icc_profile=profile)
    tx, sig = type_layers(is4, variant)
    tx.save(folder / (name + "_标题.png"))
    sig.save(folder / "频道署名.png")
    b.alpha_composite(tx)
    b.alpha_composite(sig)
    b = b.convert("RGB").resize(size, R)
    b = b.filter(ImageFilter.UnsharpMask(radius=1.25, percent=19, threshold=4))
    exif = Image.Exif()
    exif[0x9C9B] = (title + "\x00").encode("utf-16le")
    exif[0x9C9D] = ("好白一只鲸\x00").encode("utf-16le")
    exif[0x013B] = "Hao Bai Yi Zhi Jing"
    exif[0x010E] = "GPT-6.3 Astra x Blender | Sci-Fi Android Assembly Animation"
    exif[0x0131] = "LabAPI / gpt-image-2.6-sunburst + Pillow / OpenCV"
    fn = Path("送审") / (title + "_" + asp + ".jpg")
    b.save(fn, "JPEG", subsampling=0, quality=96, icc_profile=profile, exif=exif, optimize=True)
    print(fn, fn.stat().st_size)
    with Image.open(fn) as d:
        d.load()
        assert d.size == size and d.getexif()[0x9C9B].decode("utf-16le").rstrip("\0") == title
        for wid in (320, 720, 1280):
            sm = d.resize((wid, round(wid * size[1] / size[0])), R)
            sm.save(
                "预览/" + asp + "_" + str(wid) + ".jpg",
                quality=91,
                subsampling=0,
                optimize=True,
                icc_profile=profile,
            )
        ch = np.array(d.resize((1536, H), R))
        print(
            "white clip",
            round(100 * (ch.min(axis=2) >= 253).mean(), 3),
            "black clip",
            round(100 * (ch.max(axis=2) <= 3).mean(), 3),
        )
    for what, z in zip(["标题", "角标"], [tx, sig]):
        bounds = [v / p.S for v in z.getbbox()]
        print(
            what,
            bounds,
            "safety",
            round(min(bounds[0] / 1536, bounds[1] / H, 1 - bounds[2] / 1536, 1 - bounds[3] / H), 4),
        )
    return fn


if __name__ == "__main__":
    for folder in ("送审", "预览"):
        Path(folder).mkdir(exist_ok=True)
    fn = bake("A", False)
    record = {
        fn.as_posix(): dict(sha256=hashlib.sha256(fn.read_bytes()).hexdigest(), size=[3840, 2160])
    }
    Path("排版/送审数据.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf8"
    )
