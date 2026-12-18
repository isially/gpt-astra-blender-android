from pathlib import Path
import sys, os, subprocess, cv2 as cv, numpy as np, time, json, hashlib, shutil

home = Path(__file__).resolve().parent
parent = home.parent
proj = parent.parent
tmp = home / "临时"
qa = home / "核对"
dest = proj / "交付" / "确认海报版"
for d in (tmp, qa, dest):
    d.mkdir(exist_ok=True, parents=True)
ff = os.environ.get("FFMPEG", "ffmpeg")
fp = os.environ.get("FFPROBE", "ffprobe")
title = "GPT-6.3 Astra × Blender｜科幻机器人装配动画展示"


def oldver(quality):
    return proj / "交付" / ("机械觉醒｜好白一只鲸_" + quality + ".mp4")


def ver(quality):
    return dest / (title + "_" + quality + ".mp4")


def run(args, **kw):
    return subprocess.run([str(x) for x in args], check=True, **kw)


def cmd(args):
    return subprocess.check_output([str(x) for x in args])


def sha(file):
    with open(file, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def grab(f):
    return cv.imdecode(np.fromfile(f, dtype="uint8"), -1)


def jpg(f, p, q=88):
    cv.imencode(".jpg", p, [cv.IMWRITE_JPEG_QUALITY, q])[1].tofile(f)


def posters():
    for meta in (
        proj / "海报设计/排版/送审数据.json",
        proj / "海报设计/排版/4比3_原图重排/核验.json",
    ):
        d = json.loads(meta.read_text(encoding="utf-8"))
        if meta.name == "送审数据.json":
            name = "送审/" + title + "_16比9.jpg"
            digest = d[name]["sha256"]
        else:
            name = d["output"]
            digest = d["sha256"]
        f = proj / "海报设计" / name
        assert sha(f) == digest and ("原图重排" in f.name or "16比9" in f.name)
        if not (dest / f.name).exists() or sha(dest / f.name) != digest:
            shutil.copy2(f, dest / f.name)
        assert sha(dest / f.name) == digest


def verify_sources():
    for s in json.loads((parent / "qa/验收数据.json").read_text(encoding="utf8")):
        assert sha(proj / "交付" / s["name"]) == s["sha256"]
    posters()


def rebuild():
    # Regenerate only 97-143 from uncompressed source before the next closed GOP.
    input_file = next(proj.glob("OpenAI Astra*.mp4"))
    assert sha(input_file) == "7cb5aa3074ebbd68bafe77ea52539f85907f8d7426a75a54657ceb6cfc02f955"
    work = tmp / "regen"
    work.mkdir(exist_ok=True)
    (work / "src").mkdir(exist_ok=True)
    (work / "output").mkdir(exist_ok=True)
    src = work / "src/bgr.raw"
    run(
        [
            ff,
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-y",
            "-i",
            input_file,
            "-an",
            "-frames:v",
            "145",
            "-pix_fmt",
            "bgr24",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            src,
        ]
    )
    assert src.stat().st_size == 145 * 1920 * 1080 * 3
    for name in ("base.py", "master.py"):
        shutil.copy2(parent / name, work / name)
    env = dict(os.environ, ANDROID_INPUT=str(input_file), ANDROID_FRAME_COUNT="145")
    run([os.getenv("GPU_PYTHON", sys.executable), "master.py", "97", "143"], cwd=work, env=env)
    assert (work / "output/uhd.raw").stat().st_size == 47 * 2160 * 3840 * 3


if __name__ == "__main__":
    verify_sources()
    rebuild()
    print("Uncompressed first assembly frames ready", flush=True)
