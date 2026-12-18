from assets import *


def packets(f):
    p = json.loads(
        cmd(
            [
                fp,
                "-v",
                "error",
                "-show_packets",
                "-show_streams",
                "-show_data_hash",
                "sha256",
                "-show_entries",
                "packet=stream_index,pts,dts,duration,data_hash:stream=codec_name,codec_tag_string,nb_frames,start_time,duration,time_base,width,height,profile,color_space,color_primaries,color_transfer,pix_fmt,channels,sample_rate,bit_rate:format_tags=title,comment",
                "-of",
                "json",
                f,
            ]
        )
    )
    return (
        p["streams"],
        p["format"]["tags"],
        [
            [
                [x[k] for k in ("pts", "dts", "duration", "data_hash")]
                for x in p["packets"]
                if x["stream_index"] == i
            ]
            for i in range(2)
        ],
    )


def compare(q):
    f = ver(q)
    s, tags, (v, a) = packets(f)
    olds, oldtags, (ov, oa) = packets(oldver(q))
    assert tags["title"] == title and "机械觉醒" not in str(tags)
    assert all(z["duration"] == "75.125000" and float(z["start_time"]) == 0 for z in s)
    assert s[0]["color_space"] == s[0]["color_primaries"] == s[0]["color_transfer"] == "bt709"
    assert len(v) == len(ov) == 1803
    assert sorted(r[0] for r in v) == list(range(0, 1803000, 1000)) and np.all(
        np.diff([r[1] for r in v]) == 1000
    )
    assert all(r[2] == 1000 for r in v)
    assert len(oa) == len(a) and a == oa
    assert all(r[0] >= 144000 for r in v[144:])
    print(q, "packets equal from 144", v[144:] == ov[144:], "audio unchanged", a == oa, flush=True)
    assert v[144:] == ov[144:]
    res = {
        "name": f.name,
        "sha256": sha(f),
        "bytes": f.stat().st_size,
        "streams": s,
        "metadata": tags,
        "continuous_24fps": True,
        "identical_audio_packets": len(a),
        "identical_video_packets_from_frame_144": len(v) - 144,
    }
    return res


if __name__ == "__main__":
    a = [compare(q) for q in ("1080p", "4K")]
    (qa / "封装核对.json").write_text(json.dumps(a, ensure_ascii=False, indent=2), encoding="utf8")
