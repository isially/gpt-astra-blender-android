from assets import *


def describe(f):
    return json.loads(
        cmd(
            [
                fp,
                "-v",
                "error",
                "-of",
                "json",
                "-select_streams",
                "v:0",
                "-show_data_hash",
                "sha256",
                "-show_entries",
                "stream=codec_tag_string,codec_name,profile,level,extradata_hash,extradata_size,time_base,pix_fmt,has_b_frames,color_range,color_primaries,color_space,color_transfer,width,height,r_frame_rate",
                f,
            ]
        )
    )["streams"][0]


def header():
    shared = [
        "-map_metadata",
        "-1",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_range",
        "tv",
        "-video_track_timescale",
        "24000",
    ]
    run(
        [
            ff,
            "-v",
            "warning",
            "-nostdin",
            "-y",
            "-f",
            "rawvideo",
            "-s:v",
            "3840x2160",
            "-pix_fmt",
            "bgr24",
            "-r",
            "24",
            "-i",
            tmp / "opening.bgr",
            "-filter_complex",
            "[0:v]split=2[aa][bb];[aa]scale=3840:2160:flags=bicubic+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=p010le[uhd];[bb]scale=1920:1080:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=yuv420p[hd]",
            "-map",
            "[uhd]",
            "-c:v",
            "hevc_nvenc",
            "-profile:v",
            "main10",
            "-tag:v",
            "hvc1",
            "-preset",
            "p6",
            "-tune",
            "hq",
            "-rc",
            "vbr",
            "-cq",
            "15",
            "-b:v",
            "0",
            "-maxrate",
            "95M",
            "-bufsize",
            "190M",
            "-spatial-aq",
            "1",
            "-aq-strength",
            "5",
            "-rc-lookahead",
            "24",
            "-bf",
            "4",
            "-g",
            "72",
            *shared,
            tmp / "initial_4K.mp4",
            "-map",
            "[hd]",
            "-c:v",
            "h264_nvenc",
            "-profile:v",
            "high",
            "-preset",
            "p6",
            "-rc",
            "vbr",
            "-cq",
            "14",
            "-b:v",
            "0",
            "-maxrate",
            "45M",
            "-bufsize",
            "90M",
            "-spatial-aq",
            "1",
            "-aq-strength",
            "5",
            "-rc-lookahead",
            "24",
            "-bf",
            "3",
            "-g",
            "72",
            *shared,
            tmp / "initial_1080p.mp4",
        ]
    )
    for q in ("4K", "1080p"):
        codec, tag = ("hevc", "hvc1") if q == "4K" else ("h264", "avc1")
        run(
            [
                ff,
                "-nostdin",
                "-y",
                "-loglevel",
                "error",
                "-i",
                tmp / ("initial_" + q + ".mp4"),
                "-map",
                "0:v:0",
                "-c:v",
                "copy",
                "-bsf:v",
                codec
                + "_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
                "-tag:v",
                tag,
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-colorspace",
                "bt709",
                "-movflags",
                "+faststart+write_colr",
                tmp / ("head_" + q + ".mp4"),
            ]
        )


def combine(q):
    a = tmp / ("head_" + q + ".mp4")
    b = tmp / ("body_" + q + ".mp4")
    run(
        [
            ff,
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-y",
            "-ss",
            "6",
            "-i",
            oldver(q),
            "-map",
            "0:v:0",
            "-c",
            "copy",
            "-an",
            "-video_track_timescale",
            "24000",
            b,
        ]
    )
    s1 = describe(a)
    s2 = describe(b)
    print(
        q,
        "header differences",
        {k: (s1[k], s2.get(k)) for k in s1 if s1[k] != s2.get(k)},
        flush=True,
    )
    assert s1 == s2
    txt = tmp / ("list_" + q + ".txt")
    txt.write_text(
        "ffconcat version 1.0\nfile " + a.name + "\nduration 6.000000\nfile " + b.name + "\n",
        encoding="ascii",
    )
    new = tmp / ("new_" + q + ".mp4")
    args = [
        ff,
        "-nostdin",
        "-loglevel",
        "warning",
        "-xerror",
        "-y",
        "-f",
        "concat",
        "-auto_convert",
        "0",
        "-safe",
        "1",
        "-i",
        txt,
        "-i",
        oldver(q),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-c",
        "copy",
        "-metadata",
        "title=" + title,
        "-metadata",
        "comment=原片 Muska / 画面精修、频道包装与声音设计 好白一只鲸",
        "-tag:v",
        ("hvc1" if q == "4K" else "avc1"),
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-color_range",
        "tv",
        "-movflags",
        "+faststart+write_colr",
        "-video_track_timescale",
        "24000",
        new,
    ]
    run(args)
    assert describe(new) == s1
    print(
        cmd(
            [
                fp,
                "-v",
                "error",
                "-of",
                "compact",
                "-show_entries",
                "stream=start_time,duration,nb_frames,bit_rate:format_tags=title",
                new,
            ]
        ).decode("utf-8"),
        flush=True,
    )
    if ver(q).exists():
        shutil.copy2(ver(q), qa / ("old_" + q + "_" + str(int(time.time())) + ".mp4"))
    os.replace(new, ver(q))


def preview():
    run(
        [
            ff,
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-y",
            "-i",
            ver("1080p"),
            "-t",
            "9.000",
            "-map",
            "0:v",
            "-map",
            "0:a",
            "-c:v",
            "h264_nvenc",
            "-preset",
            "p6",
            "-rc",
            "vbr",
            "-cq",
            "15",
            "-b:v",
            "0",
            "-bf",
            "3",
            "-g",
            "72",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-ar",
            "48000",
            "-map_metadata",
            "-1",
            "-metadata",
            "title=" + title + " · 片头预览",
            "-movflags",
            "+faststart",
            qa / "片头与组装衔接_9秒.mp4",
        ]
    )


if __name__ == "__main__":
    header()
    for q in ("1080p", "4K"):
        combine(q)
    preview()
