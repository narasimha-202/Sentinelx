"""
Extracts a representative keyframe (or a small set of frames) from an
uploaded video so it can be run through the same image-based Gemini
agents used for photos. Requires ffmpeg to be installed on the host
(added to Dockerfile).
"""
import os
import uuid
import subprocess
import logging
from typing import List, Tuple

logger = logging.getLogger("sentinelx.video")

TMP_DIR = "tmp_video"
os.makedirs(TMP_DIR, exist_ok=True)


class VideoProcessingError(Exception):
    pass


def _run(cmd: List[str]) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise VideoProcessingError(result.stderr[-2000:])


def get_duration_seconds(video_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", video_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(result.stdout.strip())
    except ValueError:
        return 0.0


def extract_keyframe(video_bytes: bytes, original_filename: str = "upload.mp4") -> Tuple[bytes, str]:
    """
    Extracts a single representative frame from the middle of the video
    (a simple, reliable heuristic — disasters are usually visible
    throughout a short clip, and the midpoint avoids fade-in/out at the
    edges). Returns (jpeg_bytes, mime_type).
    """
    ext = os.path.splitext(original_filename)[1] or ".mp4"
    job_id = uuid.uuid4().hex[:10]
    video_path = os.path.join(TMP_DIR, f"{job_id}{ext}")
    frame_path = os.path.join(TMP_DIR, f"{job_id}.jpg")

    with open(video_path, "wb") as f:
        f.write(video_bytes)

    try:
        duration = get_duration_seconds(video_path)
        midpoint = max(duration / 2, 0.1)

        _run([
            "ffmpeg", "-y", "-ss", str(midpoint), "-i", video_path,
            "-frames:v", "1", "-q:v", "2", frame_path,
        ])

        if not os.path.exists(frame_path):
            raise VideoProcessingError("ffmpeg did not produce an output frame")

        with open(frame_path, "rb") as f:
            frame_bytes = f.read()
        return frame_bytes, "image/jpeg"
    finally:
        for p in (video_path, frame_path):
            if os.path.exists(p):
                os.remove(p)


def extract_frame_sequence(video_bytes: bytes, original_filename: str, count: int = 3) -> List[bytes]:
    """
    Extracts `count` evenly-spaced frames across the video. Useful when a
    single midpoint frame might miss the disaster (e.g. it appears only
    briefly). Not wired into the default pipeline yet, but available for
    a "deep scan" mode — see README for how to use it.
    """
    ext = os.path.splitext(original_filename)[1] or ".mp4"
    job_id = uuid.uuid4().hex[:10]
    video_path = os.path.join(TMP_DIR, f"{job_id}{ext}")
    with open(video_path, "wb") as f:
        f.write(video_bytes)

    frames = []
    try:
        duration = get_duration_seconds(video_path) or 1.0
        timestamps = [duration * (i + 1) / (count + 1) for i in range(count)]
        for i, ts in enumerate(timestamps):
            frame_path = os.path.join(TMP_DIR, f"{job_id}_{i}.jpg")
            _run(["ffmpeg", "-y", "-ss", str(ts), "-i", video_path, "-frames:v", "1", "-q:v", "2", frame_path])
            if os.path.exists(frame_path):
                with open(frame_path, "rb") as f:
                    frames.append(f.read())
                os.remove(frame_path)
        return frames
    finally:
        if os.path.exists(video_path):
            os.remove(video_path)
