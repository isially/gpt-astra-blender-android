from crop_master import *
from PIL import ImageDraw

L = Path("排版/16比9")
t = Image.open(L / "01_横版_标题.png")
s = Image.open(L / "频道署名.png")
parts = [
    t.crop((122, 310, 730, 500)),
    t.crop((122, 574, 1160, 1050)),
    t.crop((122, 1122, 1160, 1206)),
    s.crop((122, 1510, 544, 1626)),
]


def cleancrop():
    # Replace only the fragment of the old lettering that intersects a right-hand 4:3 cut, using the existing clean layer.
    back = (
        Image.open(L / "机身印花底图.png")
        .convert("RGB")
        .resize(hi.size, Image.Resampling.LANCZOS)
        .filter(ImageFilter.UnsharpMask(radius=1.25, percent=19, threshold=4))
    )
    mask = t.getchannel("A").resize(hi.size, Image.Resampling.LANCZOS)
    r = np.asarray(mask)[:, 960:1504]
    ma = cv.dilate((r > 0).astype("uint8") * 255, np.ones((39, 39), np.uint8))
    ma = cv.GaussianBlur(ma, (15, 15), 3)
    img = hi.crop((960, 0, 3840, 2160))
    img.paste(back.crop((960, 0, 1504, 2160)), (0, 0), Image.fromarray(ma))
    return img


def txt(positions):
    fg = Image.new("RGBA", (2880, 2160))
    for a, (x, y, w) in zip(parts, positions):
        scale = 2880 / 540
        size = (round(w * scale), round(w * scale * a.height / a.width))
        fg.alpha_composite(
            a.resize(size, Image.Resampling.LANCZOS), (round(x * scale), round(y * scale))
        )
    return fg


def add(back, positions):
    image = back.copy().convert("RGBA")
    image.alpha_composite(txt(positions))
    return image.convert("RGB")


def get_foreground():
    # Preserve the exact typeset pixels from the approved master, reflowing the Chinese subtitle at a natural phrase break.
    top = parts[2]
    val = np.array(top.getchannel("A")).max(axis=0)
    hits = np.where(val > 10)[0]
    gr = np.split(hits, np.where(np.diff(hits) > 1)[0] + 1)
    print("Chinese glyphs", [(int(g.min()), int(g.max())) for g in gr])
    split = round((gr[4][-1] + gr[5][0]) / 2)
    first = top.crop((0, 0, split, top.height))
    last = top.crop((split, 0, top.width, top.height))
    first = first.crop(first.getbbox())
    last = last.crop(last.getbbox())
    parts[:] = [parts[0], parts[1], first, last, parts[-1]]
    p = [(16, 14, 87), (16, 48, 141), (16, 132, 73), (16, 152, 87.6), (16, 362, 88)]
    return txt(p)


def render():
    back = cleancrop()
    fg = get_foreground()
    pic = back.convert("RGBA")
    pic.alpha_composite(fg)
    a = pic.convert("RGB")
    p = save(a, "4比3_保留持枪", 540)
    region = np.array(a)[:, 1160:]
    print("raw differences in right side:", np.count_nonzero(region != np.asarray(hi)[:, 2120:]))
    # Verify every part of the silhouette against the decoded master.
    xx = np.arange(2880) / (2880 / 540)
    yy = np.arange(2160) / (2880 / 540)
    poly = [
        (203, 20),
        (237, 19),
        (326, 41),
        (343, 117),
        (536, 117),
        (530, 352),
        (312, 405),
        (108, 405),
        (108, 344),
        (126, 258),
        (110, 193),
        (110, 141),
        (113, 120),
        (202, 119),
    ]
    mask = cv.fillPoly(
        np.zeros((2160, 2880), np.uint8),
        [np.round(np.asarray(poly) * 2880 / 540).astype(np.int32)],
        1,
    )
    changed = (np.asarray(a) != np.asarray(hi)[:, 960:]).any(axis=2)
    print("changed pixels in protected region", int(np.sum(changed & mask.astype(bool))))
    assert not np.any(changed & mask.astype(bool))
    assert np.array_equal(region, np.asarray(hi)[:, 2120:])
    print("bounds", fg.getbbox(), p.stat().st_size)
    a.resize((360, 270), Image.Resampling.LANCZOS).save(
        "预览/保留持枪校样.jpg", quality=92, subsampling=0
    )


if __name__ == "__main__":
    render()
