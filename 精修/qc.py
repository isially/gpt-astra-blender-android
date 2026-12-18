from encode import *
import hashlib, csv

fp = os.environ.get("FFPROBE", "ffprobe")


def movie(file):
    probe = json.loads(
        subprocess.check_output(
            [
                fp,
                "-v",
                "error",
                "-show_streams",
                "-show_packets",
                "-show_entries",
                "stream=codec_name,nb_frames,width,height,color_space,color_primaries,color_transfer,duration,channels,sample_rate,avg_frame_rate,bit_rate,pix_fmt:packet=stream_index,pts_time,duration_time",
                "-of",
                "json",
                file,
            ]
        )
    )
    pts = sorted(float(f["pts_time"]) for f in probe["packets"] if f["stream_index"] == 0)
    assert len(pts) == 1803 and max(abs(np.array(pts) - np.arange(1803) / 24)) < 0.00001
    meta = probe["streams"]
    print("Timing", meta, flush=True)
    cmd = [
        ff,
        "-v",
        "error",
        "-xerror",
        "-i",
        file,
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
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    rec = []
    check = []
    last = None
    for i in range(1803):
        a = np.frombuffer(p.stdout.read(480 * 270 * 3), "uint8").reshape(270, 480, 3)
        dif = 0 if last is None else float(cv.absdiff(a, last).mean())
        l = cv.cvtColor(a, cv.COLOR_BGR2GRAY)
        last = a
        original = frames[i]
        small = cv.resize(original, (480, 270), interpolation=cv.INTER_AREA)
        diff_o = 0 if not i else float(cv.absdiff(last_o, small).mean())
        last_o = small
        sharp = cv.Laplacian(l, cv.CV_32F).var()
        sharp0 = cv.Laplacian(cv.cvtColor(small, cv.COLOR_BGR2GRAY), cv.CV_32F).var()
        psnr = -1
        if i % 20 == 0 or i in [
            23,
            24,
            96,
            97,
            559,
            757,
            764,
            842,
            990,
            1451,
            1470,
            1489,
            1613,
            1684,
            1761,
        ]:
            ref = cv.resize(output(i), (480, 270), interpolation=cv.INTER_AREA)
            psnr = cv.PSNR(a, ref)
        rec.append([i, pts[i], l.mean(), dif, diff_o, sharp, sharp0, psnr])
        if i in [0, 48, 97, 116, 310, 564, 764, 980, 1168, 1489, 1634, 1770]:
            check.append((i, a))
    assert not p.stdout.read() and p.wait() == 0
    values = np.array(rec)
    active = values[97:1757]
    ix = values[:, 7] > 0
    overview = {
        "name": file.name,
        "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        "streams": meta,
        "frames_decoded": len(rec),
        "zero_motion": (active[active[:, 3] == 0, 0].astype(int)).tolist(),
        "motion_correlation": float(np.corrcoef(active[:, 3], active[:, 4])[0, 1]),
        "edge_energy_ratio": float(np.median(active[:, 5] / np.maximum(1, active[:, 6]))),
        "psnr_sample_count": int(ix.sum()),
        "avg_small_PSNR": float(values[ix, 7].mean()),
        "min_small_PSNR": float(values[ix, 7].min()),
        "first_black": [int(r[0]) for r in values if r[2] < 4][:1],
        "peak_motion_error": float(np.max(active[:, 3] - active[:, 4] * 1.45)),
    }
    stem = "qa/" + file.stem.split("_")[-1]
    sheet(check, 3, 154, stem + "_index.jpg")
    with open(stem + "_qc.csv", "w", newline="", encoding="utf-8-sig") as f:
        c = csv.writer(f)
        c.writerow(
            [
                "frame",
                "pts",
                "luma",
                "motion",
                "source_motion",
                "edge_energy",
                "source_edge_energy",
                "sample_psnr",
            ]
        )
        c.writerows(rec)
    print("QA", overview, flush=True)
    return overview


if __name__ == "__main__":
    results = [movie(vid) for vid in [video2, video4]]
    Path("qa/验收数据.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8"
    )
