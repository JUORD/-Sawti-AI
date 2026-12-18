# Sawti AI

Offline Arabic speech-recognition engine for Android, designed and tested first on the Samsung Galaxy A03s (4 GB RAM).

## Project goal

Build a free, fully on-device speech transcription component that can later be integrated into a video editor. Processing may be slow; stability, low peak memory use, resumability, and transcription fidelity take priority.

## Initial technical direction

- **Speech engine:** whisper.cpp (upstream project; do not fork or copy its source unnecessarily).
- **Initial model:** multilingual Whisper Base, with Tiny as a low-memory fallback.
- **Platform target:** Android, initially `arm64-v8a`.
- **Execution:** local CPU inference; no paid APIs, hosted inference, or required internet connection after model download.
- **Validation device:** Samsung Galaxy A03s, 4 GB RAM.

## Engineering principles

1. Process audio in bounded chunks rather than loading an entire recording into memory.
2. Save completed chunk results and resume interrupted jobs.
3. Keep peak memory bounded and leave headroom for Android.
4. Pause or stop safely when the device is under memory or thermal pressure.
5. Preserve repetitions, disfluencies, and incomplete words where the model can detect them; do not silently rewrite speech.
6. Treat word-level timestamps and speaker labels as separate capabilities that must be validated independently.
7. Measure real-device accuracy, memory, temperature, battery use, and processing time before selecting a default model.

## First milestone

Create a minimal Android test app around whisper.cpp, build it with GitHub Actions, and validate transcription on-device using Libyan Arabic recordings.

## Non-goals for the first milestone

- No cloud processing or paid inference services.
- No video understanding yet.
- No claims of perfect Libyan-dialect accuracy.
- No integration into the video editor until the standalone Android test passes.

## Upstream

- [whisper.cpp](https://github.com/ggml-org/whisper.cpp)
