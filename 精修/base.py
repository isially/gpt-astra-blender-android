from pathlib import Path
import numpy as np, cv2 as cv, os, sys, math, time, subprocess
from PIL import Image, ImageDraw, ImageFont
from math import sin, cos, pi

root = Path(__file__).resolve().parent
os.chdir(root)
ff = os.environ.get("FFMPEG", "ffmpeg")
ref = (
    Path(os.environ["ANDROID_INPUT"])
    if os.environ.get("ANDROID_INPUT")
    else next(root.parent.glob("OpenAI Astra*.mp4"))
)
out = root.parent / "交付"
frames = np.memmap(
    "src/bgr.raw",
    mode="r",
    dtype=np.uint8,
    shape=(int(os.getenv("ANDROID_FRAME_COUNT", "1803")), 1080, 1920, 3),
)


def imsave(f, a, quality=95):
    cv.imencode(str(f)[str(f).rindex(".") :], a, [cv.IMWRITE_JPEG_QUALITY, quality])[1].tofile(f)


def stamp(a, t):
    cv.putText(a, str(t), (12, 22), 0, 0.58, (0, 0, 0), 3, cv.LINE_AA)
    cv.putText(a, str(t), (12, 22), 0, 0.58, (255, 255, 255), 1, cv.LINE_AA)
    return a


def sheet(data, nx=4, w=330, filename="qa/inspect.jpg"):
    imgs = [
        stamp(cv.resize(a, (w, round(a.shape[0] * w / a.shape[1])), interpolation=cv.INTER_AREA), f)
        for f, a in data
    ]
    while len(imgs) % nx:
        imgs.append(imgs[-1] * 0)
    imsave(filename, np.vstack([np.hstack(imgs[i : i + nx]) for i in range(0, len(imgs), nx)]))


if __name__ == "__main__":
    sheet(
        [(i, frames[i]) for i in range(*[int(a) for a in sys.argv[1:4]])],
        int(sys.argv[4]),
        int(sys.argv[5]),
    )
