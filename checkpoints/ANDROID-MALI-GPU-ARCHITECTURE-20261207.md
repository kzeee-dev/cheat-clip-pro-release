# Android Mali-G78 Whisper GPU — implementation checkpoint

Date: 2026-12-07
Branch: `feat/android-mali-whisper-vulkan`
Base: `f2a705ccb4ae9f383ac7812da936b1a2a1090a43`

## Verified device facts

- Device family: Samsung Galaxy S21 FE, Exynos 2100, ARM64.
- Android reports `ro.hardware.vulkan=mali`.
- Vendor Vulkan driver exists at `/vendor/lib64/hw/vulkan.mali.so`.
- Vendor GLES library exists at `/vendor/lib64/egl/libGLES_mali.so`.
- Vendor feature XML advertises Vulkan API 1.1 (version 4198400).
- Termux `vulkaninfo` sees only Mesa `llvmpipe` using `lvp_icd.aarch64.json`; this is CPU software rendering, not Mali.
- Trying Android system loader via `LD_LIBRARY_PATH` and a temporary symlink still resulted in llvmpipe.
- Do not replace Termux Vulkan symlinks or modify Android vendor/system libraries.

## Repository facts

- Frontend is Capacitor 8 / React 19 / Vite 8.
- `frontend/capacitor.config.ts` app ID: `com.kzeee.cheatclippro`.
- Android platform directory is not committed/generated in the clean clone.
- Backend central transcriber is `backend/video_engine.py::transcribe_local_video_file`, re-exported from `backend/config.py` and imported by `backend/routers/analyze.py`.
- Existing Android ARM64 PRoot install uses PyTorch CPU-only; do not add CUDA/NVIDIA dependencies.

## Architecture decision (proposal; not implemented yet)

The backend runs inside Ubuntu PRoot and cannot directly call Android app JNI. A native Capacitor plugin alone is not enough to accelerate server-side Whisper. The integration needs an explicit bridge boundary:

1. Android Capacitor native component owns the Android Vulkan context and the `whisper.cpp` Vulkan runtime.
2. Backend's central `transcribe_local_video_file()` remains the single routing point for all Whisper fallback paths.
3. In APK mode, backend sends an audio payload to an authenticated loopback bridge owned by the Android app; the app returns normalized transcript segments.
4. The bridge must be started by the native app, bound only to loopback, protected by a per-session random token, and have health/readiness/shutdown diagnostics.
5. Browser-only mode and bridge-unavailable mode retain the existing CPU Whisper fallback. UI/status must say which backend actually ran; never label llvmpipe as GPU.
6. Existing direct subtitle/caption paths continue bypassing Whisper.

## Required implementation gates

- Build `whisper.cpp` for Android ARM64 with Vulkan enabled using Android NDK/CMake and official Vulkan headers.
- Verify the Android app enumerates a physical device whose name contains Mali-G78 (or the exact Mali device name returned by the driver), not llvmpipe.
- Run a short audio transcription through the native runtime and verify segment text/timestamps.
- Integrate the loopback bridge and central backend dispatch with timeouts, size limits, auth token, cleanup, and explicit CPU fallback.
- Exercise upload, YouTube-without-captions, Google Drive, Twitch, and direct URL paths. Caption-present routes should continue to skip Whisper.
- Add automated tests for bridge unavailable, bridge auth failure, malformed result, timeout, and CPU fallback.
- Build APK in GitHub Actions and test the APK on the actual SM-G990E before claiming GPU acceleration.

## Safety and scope

- No changes to `main`, old CCP worktrees, or port 8000.
- No CUDA, cuDNN, cuBLAS, NCCL, NVSHMEM, or NVIDIA packages.
- Do not merge PR #4 or this feature branch without user approval.
- This checkpoint records verified findings and implementation status. The native cross-compile now succeeds, but GPU integration is not yet implemented and no APK is claimed.


## CI build iteration — 2026-12-07

- Run #2 reached compilation after the SPIRV-Headers path fix.
- Configure passed; shader generation and ARM64 CPU backend compilation passed.
- Vulkan C++ compilation then failed because the Android NDK Vulkan headers do not provide `vulkan/vulkan.hpp`.
- Workflow fix committed separately: checkout pinned Khronos Vulkan-Headers `v1.4.321` and add its `include` directory to the C++ include path.
- Fix commit: `6f63472967bbd7f6e2eede161fb4f9ebe08d30bb`.
- The new workflow revision has been verified in the branch. A CI run for this revision is still pending; no native artifact or APK is available yet.

## CI build iteration — 2026-12-07 (verified artifact)

- CI run #5 failed because the Vulkan SPIR-V C++ header `spirv/unified1/spirv.hpp` was missing.
- Fix commit: `a394ac0f1f85f55cc686bd5b5f1600739b289062`, adding the pinned Khronos SPIRV-Headers checkout and include path.
- CI run #6: `47866408211` — **SUCCESS** on branch `feat/android-mali-whisper-vulkan`, head `2158b411d688426d8d02aca4c60573f67f8c9346`.
- Artifact: `ccp-whisper-vulkan-android-arm64`, 15,800,401 bytes ZIP, SHA-256 `840d6326b7299ec35044cdce5a64adfacfbc1085d48333fd220f128734de5d08`.
- Artifact contains six AArch64 Android shared libraries: `libggml-base.so`, `libggml-cpu.so`, `libggml-vulkan.so`, `libggml.so`, `libparakeet.so`, and `libwhisper.so`.
- Independent ELF inspection confirms Android API 29, AArch64, `libggml-vulkan.so` depends on Android `libvulkan.so`, and `libwhisper.so` links the Vulkan and CPU ggml libraries.
- CPU backend library is present. CUDA/HIP/SYCL remain disabled.
- Artifact diagnostics initially mislabeled the target as API 26 although the binaries are API 29. Workflow correction committed as `1eb74c37870262c3eefab5c9e11ad234a37b9241`: report API 29 and validate AArch64 ELF headers plus Vulkan loader/library dependencies during CI.
- **Still not verified:** APK packaging/loading, Mali-G78 physical-device enumeration, Vulkan inference, Android app bridge, and CPU fallback through the integrated bridge. No GPU acceleration claim is made.


## Successful native cross-compile — 2026-12-07

- GitHub Actions run #6: `47866408211`, commit `2158b411d688426d8d02aca4c60573f67f8c9346` — SUCCESS.
- Android NDK: `27.2.12479018`; target ABI: `arm64-v8a`; CMake configured `ANDROID_PLATFORM=android-29`.
- Vulkan linker stub: Android NDK API 29 `libvulkan.so`; CI log confirms API 29 configuration and successful link.
- Artifact: `ccp-whisper-vulkan-android-arm64`, 15,800,401 bytes; SHA-256 `840d6326b7299ec35044cdce5a64adfacfbc1085d48333fd220f128734de5d08`.
- Artifact inspection: six shared libraries are ELF64 AArch64. `libggml-vulkan.so` depends on Android `libvulkan.so`; `libwhisper.so` links to `libggml.so`, `libggml-cpu.so`, `libggml-vulkan.so`, and `libggml-base.so`. Vulkan loader symbol `vkGetInstanceProcAddr` is dynamically imported.
- Artifact's original `BUILD-STATUS.txt` incorrectly said API 26; CI log proves actual CMake target was API 29. Workflow diagnostics are being corrected and strengthened with ELF checks in the next run.
- This is a successful native library cross-compile only. It is not an APK, does not prove the physical Mali driver can be loaded, and does not prove GPU inference.
- Next gates: verify strengthened artifact diagnostics, package native libraries in the Capacitor Android app, implement authenticated loopback bridge, and run actual Mali-G78 inference plus CPU fallback tests.
