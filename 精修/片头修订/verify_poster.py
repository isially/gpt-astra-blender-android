from assets import *


def check():
    ref = grab(dest / (title + "_16比9.jpg"))
    result = {}
    for q in ("1080p", "4K"):
        W, H = (1920, 1080) if q == "1080p" else (3840, 2160)
        c = cmd(
            [
                ff,
                "-v",
                "error",
                "-nostdin",
                "-xerror",
                "-ss",
                "1.75",
                "-i",
                ver(q),
                "-an",
                "-frames:v",
                "1",
                "-vf",
                "scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=bicubic+accurate_rnd+full_chroma_int",
                "-pix_fmt",
                "bgr24",
                "-f",
                "rawvideo",
                "pipe:1",
            ]
        )
        a = np.frombuffer(c, "uint8").reshape(H, W, 3)
        b = cv.resize(ref, (W, H), interpolation=cv.INTER_AREA)

        def grey(im):
            return cv.cvtColor(im, cv.COLOR_BGR2GRAY)

        results = {}
        for name, p in [
            ("full", (0, 0, 1, 1)),
            ("title", (0.031, 0.17, 0.39, 0.71)),
            ("whale", (0.032, 0.85, 0.19, 0.95)),
            ("android", (0.4, 0.08, 0.97, 0.99)),
        ]:
            x, y, r, d = np.array(p) * np.array([W, H, W, H])
            j = np.s_[int(y) : int(d), int(x) : int(r)]
            corr = cv.matchTemplate(grey(a[j]), grey(b[j]), cv.TM_CCOEFF_NORMED).item()
            results[name] = [round(cv.PSNR(grey(a[j]), grey(b[j])), 3), round(corr, 6)]
            assert corr > 0.99
        print(q, results)
        result[q] = results
    (qa / "第42帧海报比对.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    pv = qa / "片头与组装衔接_9秒.mp4"
    meta = json.loads(
        cmd([fp, "-v", "error", "-of", "json", "-show_entries", "stream=nb_frames,duration", pv])
    )["streams"]
    assert meta[0]["nb_frames"] == "216" and all(float(s["duration"]) == 9 for s in meta)
    run([ff, "-v", "error", "-xerror", "-nostdin", "-i", pv, "-f", "null", "-"])
    print("Preview fully decoded", pv.stat().st_size)


if __name__ == "__main__":
    check()
