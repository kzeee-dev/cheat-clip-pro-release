# CCP Android Whisper Bridge — protocol draft

Status: DESIGN CONTRACT — implementation pending native Vulkan build validation.
Branch: `feat/android-mali-whisper-vulkan`
Engine candidate: `ggml-org/whisper.cpp v1.9.6`
Target: Android ARM64 / Galaxy S21 FE Exynos 2100 / Mali-G78.

## Ownership boundary

- Ubuntu PRoot backend owns media download, source handling, FFmpeg audio extraction, transcript normalization, and all existing analysis flows.
- The Android APK owns the native whisper.cpp runtime and Vulkan instance/device.
- The backend must keep `transcribe_local_video_file()` as the single routing point for Whisper-required media.
- Browser-only operation, missing bridge, bridge timeout, or GPU initialization failure must fall back to the existing CPU Whisper path.
- Direct captions/manual subtitles must continue to bypass Whisper.

## Loopback service contract

- Bind only to `127.0.0.1`; never bind to `0.0.0.0`.
- Candidate port: `18081`. Do not use backend port `8000` or the separate backend test port `18080`.
- Start/stop with the foreground Capacitor app lifecycle; do not assume the service survives app process death.
- Generate a cryptographically random per-launch bearer token (at least 256 bits). Never hardcode it, log it, persist it, or expose it in UI.
- Native plugin reports the ephemeral bridge address/token to the app frontend; frontend registers it with the local backend over the existing backend connection. Backend keeps registration in process memory only and expires it when health checks fail.
- Backend must reject non-loopback bridge addresses and must not accept arbitrary remote URLs.

## HTTP API

### `GET /v1/health`

Authenticated with `Authorization: Bearer <session-token>`.

Returns JSON fields:
- `ready`: boolean
- `engine`: `whisper.cpp`
- `backend`: `vulkan`, `cpu`, or `unavailable`
- `gpu_name`: actual Vulkan physical-device name when Vulkan is selected
- `app_session`: ephemeral session identifier

The service must not report GPU readiness until Vulkan instance creation, physical-device enumeration, and a successful native inference probe all pass.

### `POST /v1/transcribe`

Authenticated with the same bearer token. Accepts one audio payload plus:
- `sample_rate`: currently 16000
- `channels`: currently 1
- `sample_format`: `s16le`
- `language`: `id`, `en`, or omitted for auto-detection
- `word_timestamps`: false for the current CCP transcript contract

Backend extracts audio using FFmpeg to mono 16 kHz signed 16-bit PCM before sending. Native code converts PCM to float samples for whisper.cpp.

Response:
```json
{
  "engine": "whisper.cpp",
  "backend": "vulkan",
  "gpu_name": "device-reported-name",
  "segments": [
    {"text": "spoken words", "start": 0.0, "end": 2.5}
  ]
}
```

The backend converts each segment to the existing CCP shape:
`{"text": "...", "start": 0.0, "duration": 2.5}`.

## Resource and failure limits

- Enforce a configurable request-size limit and a finite inference timeout.
- Permit only one active inference per native engine instance until concurrent memory behavior is measured.
- Delete temporary PCM files/buffers after each request and release model/runtime resources on app shutdown.
- On 401, connection refusal, timeout, malformed response, native crash/restart, or unavailable GPU, record a concise diagnostic and use CPU fallback.
- Never silently label llvmpipe or another software Vulkan device as Mali/GPU acceleration.
- Do not change existing source download behavior, analysis response schema, or port 8000.

## Required validation gates

1. CI builds ARM64 shared libraries with `GGML_VULKAN=ON`; inspect ELF dependencies and exported symbols.
2. APK packages the native libraries and loads them on Android 16.
3. On-device diagnostics enumerate the physical device as Mali-G78 (or the exact device-reported Mali name), not llvmpipe.
4. Run a known short Indonesian and English audio sample through the Vulkan path and compare normalized segment output.
5. Verify CPU fallback when the app/bridge is stopped.
6. Verify upload, YouTube-without-captions, Drive, Twitch, and direct-URL paths all reach the shared transcriber.
7. Verify no bridge exposure outside loopback and no interference with ports 8000/18080.

This document is a protocol contract, not evidence that the bridge, Vulkan runtime, APK, or device inference is already implemented.
