from assets import *
import csv, re
from concurrent.futures import ThreadPoolExecutor

cv.setNumThreads(2)


def test(q):
    f = ver(q)
    refdata = np.load(tmp / "before.npy", mmap_mode="r")
    capture = [
        0,
        12,
        22,
        23,
        24,
        26,
        30,
        35,
        42,
        62,
        85,
        89,
        93,
        96,
        97,
        100,
        110,
        119,
        143,
        144,
        565,
        756,
        764,
        973,
        1486,
        1569,
        1692,
        1780,
        1802,
    ]
    oldqc = {
        int(r["frame"]): r
        for r in csv.DictReader((parent / "qa" / (q + "_qc.csv")).open(encoding="utf-8-sig"))
    }
    row = []
    prev = None
    subset = []
    args = [
        ff,
        "-nostdin",
        "-nostats",
        "-loglevel",
        "error",
        "-xerror",
        "-threads",
        "6",
        "-i",
        str(f),
        "-map",
        "0:v",
        "-an",
        "-vf",
        "scale=480:270:flags=area:in_color_matrix=bt709",
        "-pix_fmt",
        "bgr24",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    with subprocess.Popen(args, stdout=subprocess.PIPE) as p:
        for i in range(1803):
            a = np.frombuffer(p.stdout.read(480 * 270 * 3), "uint8").reshape(270, 480, 3)
            m = 0 if i == 0 else cv.absdiff(a, prev).mean()
            l = cv.cvtColor(a, cv.COLOR_BGR2GRAY).mean()
            psnr = cv.PSNR(a, refdata[i]) if i < 144 else -1
            row.append([i, i / 24, l, m, psnr, l - float(oldqc[i]["luma"])])
            prev = a
            if i in capture:
                subset.append(a)
        assert not p.stdout.read() and p.wait() == 0
    vals = np.array(row)
    with open(qa / (q + "_复核.csv"), "w", newline="", encoding="utf-8-sig") as h:
        c = csv.writer(h)
        c.writerow(
            [
                "frame",
                "seconds",
                "luma",
                "motion",
                "PSNR_vs_unencoded_480px",
                "luma_delta_vs_previous",
            ]
        )
        c.writerows(row)
    np.save(tmp / ("sample_" + q + ".npy"), np.stack(subset))
    keep = [0, 21, 24, 30, 39, 42, 56, 76, 85, 91, 95, 97, 105, 115, 143, 144]
    checks = vals[[k for k in keep], 4]
    assert np.min(vals[:1757, 2]) > 4 and not np.any(vals[97:1757, 3] == 0)
    assert np.max(np.abs(vals[145:, 5])) < 0.01
    hp = vals[:97, 4]
    gm = vals[97:144, 4]
    print(
        q,
        "PSNR intro",
        hp.min(),
        hp.mean(),
        "body",
        gm.min(),
        gm.mean(),
        "match body",
        np.max(np.abs(vals[145:, 5])),
        flush=True,
    )
    print(
        "0-2.5s duplicate frames",
        np.where(vals[1:61, 3] == 0)[0] + 1,
        "brightness 22:27",
        vals[22:28, 2].round(2),
        "96:99",
        vals[96:100, 3].round(3),
        "143:145",
        vals[143:146, 3].round(3),
        flush=True,
    )
    assert np.min(hp) > 31 and np.min(gm) > 31
    loud = (
        subprocess.run(
            [
                ff,
                "-nostdin",
                "-hide_banner",
                "-nostats",
                "-i",
                str(f),
                "-vn",
                "-af",
                "ebur128=peak=true:framelog=verbose",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            check=True,
        )
        .stderr.decode("utf8", errors="ignore")
        .split("Summary:")[-1]
    )
    (qa / (q + "_响度.txt")).write_text(loud, encoding="utf8")
    print(q, re.findall(r"(?:I:|Peak:|LRA:)\s+[-\d.]+", loud))
    return {
        "version": q,
        "frames": len(row),
        "f0_96_min_psnr": float(hp.min()),
        "f0_96_mean_psnr": float(hp.mean()),
        "f97_143_min_psnr": float(gm.min()),
        "f97_143_mean_psnr": float(gm.mean()),
        "max_luma_delta_f145_end": float(np.max(np.abs(vals[145:, 5]))),
        "motionless_body_f97_1756": np.where(vals[97:1757, 3] == 0)[0].tolist(),
        "first_dark": int(np.where(vals[:, 2] < 4)[0][0]),
        "audio": re.findall(r"(?:I:|Peak:|LRA:)\s+[-\d.]+", loud),
    }


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        done = list(pool.map(test, ["1080p", "4K"]))
    (qa / "解码复核.json").write_text(
        json.dumps(done, ensure_ascii=False, indent=2), encoding="utf8"
    )
    x = np.load(tmp / "sample_4K.npy")
    y = np.load(tmp / "sample_1080p.npy")
    print("versions side by side", np.median([cv.PSNR(s, t) for s, t in zip(x, y)]))
    j = np.vstack(
        [
            np.hstack([cv.resize(x[i], (140, 79), interpolation=cv.INTER_AREA) for i in row])
            for row in [[0, 4, 5, 7], [8, 11, 14, 16]]
        ]
    )
    jpg(qa / "成片片头缩略.jpg", j, 91)
