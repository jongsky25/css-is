"""Turn recorded tour pages into finished tutorial videos (README.md in this folder).

For each <video>_<lang>.webm beside its voiceover in DIR: trims the loading,
adds the voice, and burns in captions (each narration line while it is spoken)
in a band below the phone screen, so they never cover the page. Writes
<video>_<lang>.mp4 (H.264/AAC, plays on any phone).

    python scripts/tour_videos/build.py DIR
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
W, H, BAND = 780, 1688, 300                      # the 390x844 recording, doubled, and the caption band


def ts(t):
    h, rest = divmod(max(t, 0), 3600)
    m, s = divmod(rest, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def captions(lines, starts, total, title, path):
    events = [f"Dialogue: 0,{ts(0)},{ts(starts[1])},Title,,0,0,0,,{title}"]
    for i, line in enumerate(lines):
        end = starts[i + 1] if i + 1 < len(starts) else total
        events.append(f"Dialogue: 0,{ts(starts[i])},{ts(end)},Cap,,0,0,0,,{line}")
    path.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H + BAND}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter,34,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,2,40,40,40,1
Style: Title,Inter,26,&H00B8C4D6,&H00B8C4D6,&H00000000,&H00000000,1,0,0,0,100,100,1,0,1,0,0,8,40,40,{H + 24},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(events) + "\n", encoding="utf-8")


def main(folder):
    folder = Path(folder)
    narration = json.loads((HERE / "narration.json").read_text())["videos"]
    timings = json.loads((HERE / "timings.json").read_text())
    for webm in sorted(folder.glob("*.webm")):
        video, lang = webm.stem.rsplit("_", 1)
        audio = folder / f"{video}_{lang}.mp3"
        offset = float((folder / f"{video}_{lang}.offset").read_text())
        total = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                               "-of", "csv=p=0", str(audio)]).decode()) + 0.8
        ass = folder / f"{video}_{lang}.ass"
        captions(narration[video][lang], timings[video][lang], total, narration[video]["title"][lang], ass)
        out = folder / f"{video}_{lang}.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-ss", f"{offset:.3f}", "-i", str(webm), "-i", str(audio),
            "-filter_complex",
            f"[0:v]scale={W}:{H}:flags=lanczos,pad={W}:{H + BAND}:0:0:color=0x10141c,fps=30,ass={ass.name}[v]",
            "-map", "[v]", "-map", "1:a", "-t", f"{total:.2f}", "-af", "apad",
            "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out),
        ], check=True, cwd=folder)
        print(out)


if __name__ == "__main__":
    main(sys.argv[1])
