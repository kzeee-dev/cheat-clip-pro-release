"""Docker-only end-to-end smoke test for local upload -> FFmpeg render -> download.

Run inside the built container after the API health check. Uses a generated,
two-second source clip and makes no external network/API calls.
"""
import json
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from uuid import uuid4


BASE = "http://127.0.0.1:8000"


def request_json(path, payload=None, timeout=30):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
        method="POST" if data is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def main():
    from backend.config import EXPORTS_DIR, TEMP_DIR, UPLOADS_DIR

    token = uuid4().hex[:10]
    source = Path(tempfile.gettempdir()) / f"ccp-e2e-{token}.mp4"
    downloaded = Path(tempfile.gettempdir()) / f"ccp-e2e-output-{token}.mp4"
    uploaded_name = None
    output_name = None
    batch_id = None
    zip_name = None

    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                "-t", "3", "-c:v", "libx264", "-preset", "ultrafast",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart",
                str(source),
            ],
            check=True,
            timeout=30,
        )
        source_bytes = source.read_bytes()
        boundary = "----CCPE2E" + token
        multipart = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="smoke-source.mp4"\r\n'
            "Content-Type: video/mp4\r\n\r\n"
        ).encode() + source_bytes + f"\r\n--{boundary}--\r\n".encode()
        upload_req = urllib.request.Request(
            BASE + "/api/upload-video",
            data=multipart,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        with urllib.request.urlopen(upload_req, timeout=30) as response:
            uploaded = json.loads(response.read().decode("utf-8"))
        assert uploaded.get("success") is True, uploaded
        uploaded_name = uploaded["saved_name"]
        print("E2E_UPLOAD_OK", uploaded["video_id"], uploaded["duration"])

        render_request = {
            "video_url": uploaded["video_url"],
            "video_id": uploaded["video_id"],
            "clips": [{
                "start_time": 0,
                "end_time": 2,
                "title": "CI Render",
                "custom_title": "CI Render",
            }],
            "settings": {
                "aspect_ratio": "9:16",
                "background_style": "black",
                "enable_face_tracking": False,
                "title_position": "none",
                "subtitles_enabled": False,
                "caption_style": "none",
                "hardware_accel": "cpu",
                "render_mode": "separate",
            },
        }
        started = request_json("/api/render-batch", render_request)
        batch_id = started["batch_id"]
        print("E2E_BATCH_STARTED", batch_id)

        req = urllib.request.Request(BASE + f"/api/render-progress/{batch_id}")
        with urllib.request.urlopen(req, timeout=210) as response:
            final_state = None
            deadline = time.monotonic() + 200
            while time.monotonic() < deadline:
                line = response.readline()
                if not line:
                    break
                line = line.decode("utf-8", errors="replace").strip()
                if not line.startswith("data: "):
                    continue
                state = json.loads(line[6:])
                if state.get("overall_status") in ("completed", "error"):
                    final_state = state
            if final_state is None:
                raise RuntimeError("Render progress stream ended without a terminal state")

        clips = final_state.get("clips") or []
        if final_state.get("overall_status") != "completed" or not clips or clips[0].get("status") != "completed":
            raise RuntimeError("Render failed: " + json.dumps(final_state, ensure_ascii=False))
        clip_url = clips[0].get("download_url")
        if not clip_url:
            raise RuntimeError("Render completed without a download URL")
        output_name = clip_url.split("?", 1)[0].rsplit("/", 1)[-1]

        with urllib.request.urlopen(BASE + clip_url, timeout=30) as response:
            downloaded.write_bytes(response.read())
        assert downloaded.stat().st_size > 10000, "Rendered MP4 is unexpectedly small"
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries",
                "stream=codec_type,width,height,codec_name:format=duration",
                "-of", "json", str(downloaded),
            ],
            check=True, capture_output=True, text=True, timeout=20,
        )
        metadata = json.loads(probe.stdout)
        video = next(s for s in metadata["streams"] if s.get("codec_type") == "video")
        assert video.get("width") == 1080 and video.get("height") == 1920, video
        assert video.get("codec_name") == "h264", video
        print("E2E_RENDER_OK", json.dumps({
            "batch_id": batch_id,
            "output": output_name,
            "bytes": downloaded.stat().st_size,
            "video": video,
            "duration": metadata.get("format", {}).get("duration"),
        }))

        zip_url = final_state.get("zip_url")
        if not zip_url:
            raise RuntimeError("Render completed without a batch ZIP URL")
        with urllib.request.urlopen(BASE + zip_url, timeout=30) as response:
            zip_bytes = response.read()
        assert len(zip_bytes) > 10000, "Batch ZIP is unexpectedly small"
        print("E2E_BATCH_ZIP_OK", len(zip_bytes), "bytes")

    finally:
        source.unlink(missing_ok=True)
        downloaded.unlink(missing_ok=True)
        if uploaded_name:
            (UPLOADS_DIR / uploaded_name).unlink(missing_ok=True)
        if output_name:
            (EXPORTS_DIR / output_name).unlink(missing_ok=True)
        if batch_id:
            (EXPORTS_DIR / f"cheat_clip_pro_{batch_id}.zip").unlink(missing_ok=True)
            (TEMP_DIR / f"{batch_id}_clip_0_raw.mp4").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
