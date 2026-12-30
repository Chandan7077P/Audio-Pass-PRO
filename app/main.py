from pathlib import Path
import shutil, subprocess, tempfile, uuid
from typing import Literal
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
WORK = Path(tempfile.gettempdir()) / "audio-pass-pro"
WORK.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Audio Pass Pro", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

ALLOWED = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac"}
MAX_BYTES = 100 * 1024 * 1024

def ffmpeg_path():
    path = shutil.which("ffmpeg")
    if not path:
        raise HTTPException(503, "FFmpeg is not installed. Install FFmpeg and restart the server.")
    return path

def run_ffmpeg(args):
    proc = subprocess.run(args, capture_output=True, text=True, timeout=900)
    if proc.returncode:
        detail = (proc.stderr or proc.stdout or "Audio processing failed")[-2500:]
        raise HTTPException(422, f"Could not process this audio: {detail}")

@app.get("/", response_class=HTMLResponse)
def home():
    return (STATIC / "index.html").read_text(encoding="utf-8")

@app.get("/api/health")
def health():
    return {"ok": True, "ffmpeg_available": bool(shutil.which("ffmpeg"))}

@app.post("/api/process")
async def process_audio(
    file: UploadFile = File(...),
    operation: Literal["normalize", "convert", "chunk", "pitch", "tempo"] = Form("normalize"),
    output_format: Literal["mp3", "wav", "flac"] = Form("mp3"),
    target_lufs: float = Form(-16.0),
    pitch_semitones: float = Form(0.0),
    tempo: float = Form(1.0),
    chunk_seconds: int = Form(60),
):
    ffmpeg = ffmpeg_path()
    original_name = Path(file.filename or "audio").name
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED:
        raise HTTPException(415, "Supported input formats: MP3, WAV, FLAC, M4A, OGG and AAC.")
    if operation == "chunk" and not 5 <= chunk_seconds <= 600:
        raise HTTPException(400, "Chunk duration must be between 5 and 600 seconds.")
    if operation == "pitch" and not -12 <= pitch_semitones <= 12:
        raise HTTPException(400, "Pitch adjustment must be between -12 and +12 semitones.")
    if operation == "tempo" and not 0.5 <= tempo <= 2:
        raise HTTPException(400, "Tempo multiplier must be between 0.5 and 2.0.")
    if operation == "normalize" and not -24 <= target_lufs <= -8:
        raise HTTPException(400, "Target loudness must be between -24 and -8 LUFS.")

    job = WORK / uuid.uuid4().hex
    job.mkdir()
    source = job / f"source{ext}"
    size = 0
    try:
        with source.open("wb") as out:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(413, "Maximum upload size is 100 MB.")
                out.write(chunk)

        probe = subprocess.run(
            [shutil.which("ffprobe") or "ffprobe", "-v", "error", "-show_entries",
             "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(source)],
            capture_output=True, text=True, timeout=30
        )
        try:
            duration = float(probe.stdout.strip())
        except ValueError:
            raise HTTPException(422, "The uploaded file does not appear to be a valid audio file.")
        if duration <= 0 or duration > 7200:
            raise HTTPException(400, "Audio duration must be between 1 second and 2 hours.")

        codec = {"mp3": "libmp3lame", "wav": "pcm_s16le", "flac": "flac"}[output_format]
        if operation == "chunk":
            outdir = job / "chunks"
            outdir.mkdir()
            pattern = outdir / "part_%03d." + Path(f"x.{output_format}").suffix
            # strftime is not used; segment muxer creates numbered files.
            pattern = str(outdir / f"part_%03d.{output_format}")
            run_ffmpeg([ffmpeg, "-y", "-i", str(source), "-f", "segment",
                        "-segment_time", str(chunk_seconds), "-reset_timestamps", "1",
                        "-c:a", codec, pattern])
            chunks = sorted(outdir.glob(f"*.{output_format}"))
            if not chunks:
                raise HTTPException(422, "No audio chunks were created.")
            archive = job / "audio-chunks.zip"
            import zipfile
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
                for p in chunks:
                    z.write(p, p.name)
            return FileResponse(archive, filename="audio-chunks.zip", media_type="application/zip")

        output = job / f"processed.{output_format}"
        args = [ffmpeg, "-y", "-i", str(source), "-vn"]
        if operation == "normalize":
            args += ["-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11"]
        elif operation == "pitch":
            rate = 2 ** (pitch_semitones / 12)
            args += ["-af", f"asetrate=44100*{rate:.8f},aresample=44100,atempo={1/rate:.8f}"]
        elif operation == "tempo":
            args += ["-af", f"atempo={tempo:.5f}"]
        args += ["-c:a", codec, str(output)]
        run_ffmpeg(args)
        return FileResponse(output, filename=f"audio-pass-{operation}.{output_format}",
                            media_type={"mp3":"audio/mpeg","wav":"audio/wav","flac":"audio/flac"}[output_format])
    finally:
        await file.close()
        # Job files are retained briefly for FileResponse streaming; cleanup is handled by OS/temp policy.

