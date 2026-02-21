import os
import subprocess
import tempfile
import pysrt


class VideoProcessor:
    """
    Handles video processing tasks using FFmpeg, specifically burning subtitles.
    """

    def __init__(self):
        """
        Initialize the VideoProcessor.
        """
        pass

    def _normalize_subtitles_to_single_line(self, subtitle_path: str) -> str:
        """
        Create a temporary SRT file where:
        - Each subtitle's text is on one line (no line breaks).
        - Overlapping timings are removed so only one subtitle is visible at a time.
        Returns the path to the temporary file.
        """
        subs = pysrt.open(subtitle_path)
        # Single line per subtitle
        for sub in subs:
            sub.text = sub.text.replace("\n", " ").replace("\r", " ").strip()
            while "  " in sub.text:
                sub.text = sub.text.replace("  ", " ")

        # Remove overlaps: when the next subtitle starts, end the current one
        # so only one subtitle is on screen at a time (consistent reading order).
        gap_ms = 50
        for i in range(len(subs) - 1):
            if subs[i].end.ordinal > subs[i + 1].start.ordinal:
                new_end_ms = subs[i + 1].start.ordinal - gap_ms
                if new_end_ms > subs[i].start.ordinal:
                    subs[i].end = pysrt.SubRipTime.from_ordinal(new_end_ms)

        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".srt", delete=False, encoding="utf-8")
        tmp.close()
        subs.save(tmp.name, encoding="utf-8")
        return tmp.name

    def burn_subtitles(self, video_path: str, subtitle_path: str, output_path: str):
        """
        Hardcode (burn) subtitles into the video.
        Subtitle text is normalized to a single line per cue before burning.

        Args:
            video_path (str): Path to the input video file.
            subtitle_path (str): Path to the subtitle file (.srt).
            output_path (str): Path to save the output video.
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")
        if not os.path.exists(subtitle_path):
            raise FileNotFoundError(f"Subtitle file not found: {subtitle_path}")

        print(f"Burning subtitles from {subtitle_path} into {video_path}...")
        temp_srt_path = self._normalize_subtitles_to_single_line(subtitle_path)
        try:
            escaped_subtitle_path = temp_srt_path.replace("\\", "/").replace(":", "\\:").replace("'", "'\\''")
            # Single line at bottom: smaller font + horizontal margins to reduce wrapping
            force_style = (
                "FontName=Arial,"
                "FontSize=20,"
                "PrimaryColour=&H00FFFFFF,"
                "OutlineColour=&H00000000,"
                "BackColour=&H80000000,"
                "BorderStyle=4,"
                "Outline=1,"
                "Shadow=0,"
                "MarginV=28,"
                "MarginL=60,"
                "MarginR=60,"
                "Alignment=2"
            )
            subtitle_filter = f"subtitles='{escaped_subtitle_path}':force_style='{force_style}'"
            cmd = [
                "ffmpeg",
                "-y",
                "-i", video_path,
                "-vf", subtitle_filter,
                "-c:v", "libx264",
                "-c:a", "copy",
                "-preset", "medium",
                "-crf", "23",
                output_path
            ]
            print("Running ffmpeg command...")
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                print(f"FFmpeg stderr: {result.stderr}")
                raise Exception(f"FFmpeg failed with return code {result.returncode}")
            print(f"Video saved to {output_path}")
            return output_path
        finally:
            if os.path.exists(temp_srt_path):
                os.unlink(temp_srt_path)
