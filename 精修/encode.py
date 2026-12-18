from paint import *
import json

intro = np.memmap("output/intro.raw", mode="r", dtype="uint8", shape=(97, 2160, 3840, 3))
name = "机械觉醒"
video4 = out / (name + "｜好白一只鲸_4K.mp4")
video2 = out / (name + "｜好白一只鲸_1080p.mp4")


def output(i):
    if i < 97:
        return intro[i]
    if i in head or i in torso:
        return painted(i)
    return master[i - 97]


def encode(test=False):
    a, b = (0, 1803)
    ranges = (
        [(0, 110), (549, 591), (746, 772), (917, 951), (1439, 1516), (1623, 1639)]
        if test
        else [(a, b)]
    )
    audio = "output/混音母带.wav"
    vid = "qa/联剪检查.mp4" if test else video4
    vhd = "qa/联剪检查_1080.mp4" if test else video2
    if test:
        from scipy.io import wavfile

        sr, x = wavfile.read(audio)
        audio = "qa/联剪检查.wav"
        wavfile.write(audio, sr, np.concatenate([x[i * 2000 : j * 2000] for i, j in ranges]))
    shared = [
        "-map_metadata",
        "-1",
        "-metadata",
        "title=机械觉醒  |  GPT-6.3 Astra × Blender",
        "-metadata",
        "comment=原片 Muska / 画面精修、频道包装与声音设计 好白一只鲸",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_range",
        "tv",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-b:a",
        "320k",
        "-movflags",
        "+faststart",
        "-video_track_timescale",
        "24000",
    ]
    cmd = [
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
        "pipe:0",
        "-i",
        audio,
        "-filter_complex",
        "[0:v]split=2[aa][bb];[aa]scale=3840:2160:flags=bicubic+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=p010le[uhd];[bb]scale=1920:1080:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=yuv420p[hd]",
        "-map",
        "[uhd]",
        "-map",
        "1:a",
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
        str(vid),
        "-map",
        "[hd]",
        "-map",
        "1:a",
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
        str(vhd),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pipe:
        t = time.perf_counter()
        for first, last in ranges:
            for i in range(first, last):
                pipe.stdin.write(memoryview(output(i)))
                if i % 100 == 0:
                    print(i, round(time.perf_counter() - t, 2), flush=True)
        pipe.stdin.close()
        code = pipe.wait()
        if code != 0:
            raise RuntimeError(code)
    print("COMPLETE", flush=True)


if __name__ == "__main__":
    encode("test" in sys.argv)
