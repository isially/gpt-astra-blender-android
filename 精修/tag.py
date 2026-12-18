import subprocess, os, json
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
ff = os.environ.get("FFMPEG", "ffmpeg")
fp = os.environ.get("FFPROBE", "ffprobe")
for vid in Path("../交付").glob("机械觉醒｜好白一只鲸_*.mp4"):
    codec = "hevc" if "4K" in vid.stem else "h264"
    new = Path("output") / vid.name
    subprocess.run(
        [
            ff,
            "-y",
            "-loglevel",
            "error",
            "-i",
            vid,
            "-map",
            "0",
            "-c",
            "copy",
            "-bsf:v",
            codec + "_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
            "-tag:v",
            "hvc1" if codec == "hevc" else "avc1",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-movflags",
            "+faststart+write_colr",
            new,
        ],
        check=True,
    )
    a = json.loads(
        subprocess.check_output([fp, "-v", "error", "-show_streams", "-of", "json", new])
    )
    st = a["streams"][0]
    print(
        new,
        st.get("color_space"),
        st.get("color_primaries"),
        st.get("color_transfer"),
        st.get("nb_frames"),
    )
    assert st["nb_frames"] == "1803" and st["color_primaries"] == st["color_transfer"] == "bt709"
    os.replace(new, vid)
