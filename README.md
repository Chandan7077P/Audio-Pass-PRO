# Audio Pass Pro — MVP

A browser-based audio preparation and processing application. It supports audio loudness normalization, format conversion, chunk splitting, pitch shifting and tempo adjustment.

## Requirements
- Python 3.10+
- FFmpeg and ffprobe installed and available on PATH

## Run locally

### 1. Install FFmpeg
- Windows: install FFmpeg and add its `bin` folder to PATH.
- Ubuntu/Debian: `sudo apt update && sudo apt install ffmpeg`
- macOS: `brew install ffmpeg`

### 2. Install Python dependencies
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Start
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000

## Docker
```bash
docker compose up --build
```
Open http://localhost:8000

## Operations
- Normalize: FFmpeg `loudnorm` filter; default target -16 LUFS.
- Convert: MP3, WAV or FLAC.
- Chunk: split into numbered segments and return a ZIP archive.
- Pitch: shift by -12 to +12 semitones while approximately preserving duration.
- Tempo: change playback speed from 0.5x to 2.0x.

## API
`POST /api/process` multipart fields:
- `file` (required)
- `operation`: normalize | convert | chunk | pitch | tempo
- `output_format`: mp3 | wav | flac
- `target_lufs`: -24 to -8
- `pitch_semitones`: -12 to 12
- `tempo`: 0.5 to 2
- `chunk_seconds`: 5 to 600

`GET /api/health` reports whether FFmpeg is available.

## Production notes
This is an MVP, not a hardened multi-tenant service. Before public deployment, add authentication, per-user quotas, request rate limits, durable job storage, background workers, automatic cleanup of temporary job directories, HTTPS, monitoring and malware/content validation. Set reverse-proxy upload limits consistently. The server currently accepts files up to 100 MB and audio up to 2 hours.

This app provides ordinary audio preparation and transformation. It does not implement copyright-detection evasion or platform safeguard circumvention.


## Deploy online (mobile-friendly website)

The frontend is responsive and works in a mobile browser. The audio processing needs a server, so do not upload only `index.html` to static hosting.

### Render deployment
1. Create a GitHub repository and upload the contents of this project.
2. Sign in to Render and choose **New → Blueprint**.
3. Connect the repository containing `render.yaml`.
4. Render builds the Docker image (including FFmpeg) and deploys the FastAPI website.
5. Open the HTTPS URL Render gives you on your phone.

The included `render.yaml` uses the Starter plan because audio processing needs server CPU and memory. For real public use, configure authentication, upload limits, rate limiting, job cleanup and suitable persistent/temporary storage. The starter deployment is a basic MVP, not a production-hardened multi-user service.
