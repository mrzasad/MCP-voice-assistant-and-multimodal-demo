import json
import os
import tempfile
import asyncio
import time
import requests

from dotenv import load_dotenv, find_dotenv
from speechmatics.tts import AsyncClient as TTSClient, Voice, OutputFormat

dotenv_path = find_dotenv(usecwd=True)
if dotenv_path:
    load_dotenv(dotenv_path)

SPEECHMATICS_API_KEY = os.environ.get("SPEECHMATICS_API_KEY")
if not SPEECHMATICS_API_KEY:
    raise KeyError("SPEECHMATICS_API_KEY is missing from the environment. Add it to your .env file.")

# Voice configuration mapping
voice_mapping = {
    "Sarah (UK Female)": Voice.SARAH,
    "Theo (UK Male)": Voice.THEO,
    "Megan (US Female)": Voice.MEGAN,
}

# -------------------------
# AUDIO CONVERSION
# -------------------------
def convert_to_wav(audio_bytes):
    with open("input.wav", "wb") as f:
        f.write(audio_bytes)
        
    return "input.wav"

# -------------------------
# STT (Speechmatics)
# -------------------------
def transcribe(audio_bytes, progress=None):
    if progress:
        progress.progress(20)

    wav_path = convert_to_wav(audio_bytes)
    if progress:
        progress.progress(40)

    url = "https://asr.api.speechmatics.com/v2/jobs/"
    headers = {"Authorization": f"Bearer {SPEECHMATICS_API_KEY}"}

    files = {
        "data_file": ("input.wav", open(wav_path, "rb"), "audio/wav"),
        "config": (None, json.dumps({
            "type": "transcription",
            "transcription_config": {"language": "en"}
        }), "application/json")
    }

    res = requests.post(url, headers=headers, files=files)
    if res.status_code != 201 and res.status_code != 200:
        raise Exception(f"Speechmatics API Error (Status {res.status_code}): {res.text}")
    job_id = res.json()["id"]

    if progress:
        progress.progress(60)

    status_url = f"https://asr.api.speechmatics.com/v2/jobs/{job_id}"

    while True:
        status = requests.get(status_url, headers=headers).json()
        if status["job"]["status"] == "done":
            break
        time.sleep(1)

    transcript_url = f"https://asr.api.speechmatics.com/v2/jobs/{job_id}/transcript?format=txt"
    text = requests.get(transcript_url, headers=headers).text

    if progress:
        progress.progress(100)
    return text.strip()

# -------------------------
# TTS (Speechmatics)
# -------------------------
async def tts_async(text, voice_enum):
    async with TTSClient(api_key=SPEECHMATICS_API_KEY) as client:
        async with await client.generate(
            text=text,
            voice=voice_enum,
            output_format=OutputFormat.WAV_16000
        ) as response:

            audio = b''.join([
                chunk async for chunk in response.content.iter_chunked(1024)
            ])

            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
                f.write(audio)
                return f.name

def generate_tts(text, voice_name):
    voice_enum = voice_mapping.get(voice_name, Voice.SARAH)
    return asyncio.run(tts_async(text, voice_enum))
