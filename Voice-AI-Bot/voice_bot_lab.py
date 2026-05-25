"""
voice_bot_lab.py  —  LAB SCAFFOLD

Welcome to the Voice AI Bot lab!

This file is a working TEXT-ONLY Gemini chatbot. Your job is to add
3 modalities by pasting 3 snippets from snippets.txt:
  - SNIPPET 1: STT   (speech-to-text via Speechmatics)
  - SNIPPET 2: TTS   (text-to-speech via Speechmatics)
  - SNIPPET 3: IMAGE (upload images for Gemini to see)

For each snippet:
  1. Paste the function block into the matching "=== STEP N ===" section.
  2. Scroll to the "=== STEP N WIRING ===" marker and uncomment the lines.

Streamlit auto-reloads on save -- no need to restart the server.
"""

import streamlit as st
import json, tempfile, asyncio, time, os
import requests

from google import genai
from speechmatics.tts import AsyncClient as TTSClient, Voice, OutputFormat
from dotenv import load_dotenv, find_dotenv

# -------------------------
# API KEYS & ENV
# -------------------------
dotenv_path = find_dotenv(usecwd=True)
if not dotenv_path:
    raise FileNotFoundError("Could not find .env file at the project root. Please create one.")
load_dotenv(dotenv_path)

GENAI_API_KEY = os.environ.get("GENAI_API_KEY")
if not GENAI_API_KEY:
    raise KeyError("GENAI_API_KEY is missing from the environment.")

SPEECHMATICS_API_KEY = os.environ.get("SPEECHMATICS_API_KEY")
if not SPEECHMATICS_API_KEY:
    raise KeyError("SPEECHMATICS_API_KEY is missing from the environment.")

genai_client = genai.Client(api_key=GENAI_API_KEY)

# -------------------------
# PAGE INIT
# -------------------------
st.set_page_config(page_title="Multimodal Voice Bot - Lab", layout="centered")
st.title("🎤🖼️ Multimodal Voice + Image Chatbot - Lab")
st.toast("✅ APIs ready", icon="✅")

if "messages" not in st.session_state:
    st.session_state.messages = []

# -------------------------
# VOICE CONFIG  (UI is rendered now; wired in STEP 2)
# -------------------------
voice_mapping = {
    "Sarah (UK Female)": Voice.SARAH,
    "Theo (UK Male)": Voice.THEO,
    "Megan (US Female)": Voice.MEGAN,
      
}

voice = st.selectbox("Select Voice", options=list(voice_mapping.keys()))
use_voice = st.toggle("🔊 Enable Voice Reply", value=True)


# =========================================================
# === STEP 1: STT — paste SNIPPET 1 here ===
# Adds convert_to_wav() and transcribe().
# Don't forget: also uncomment "=== STEP 1 WIRING ===" below.
# =========================================================


def convert_to_wav(audio_bytes):
    with open("input.wav", "wb") as f:
        f.write(audio_bytes)

    return "input.wav"
	
def transcribe(audio_bytes, progress):
    """Speech-to-text via Speechmatics: convert → POST job → poll until done → GET transcript."""
    progress.progress(20)

    wav_path = convert_to_wav(audio_bytes)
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

    progress.progress(60)

    status_url = f"https://asr.api.speechmatics.com/v2/jobs/{job_id}"
    while True:
        status = requests.get(status_url, headers=headers).json()
        if status["job"]["status"] == "done":
            break
        time.sleep(1)

    transcript_url = f"https://asr.api.speechmatics.com/v2/jobs/{job_id}/transcript?format=txt"
    text = requests.get(transcript_url, headers=headers).text

    progress.progress(100)
    return text.strip()




# =========================================================
# === STEP 2: TTS — paste SNIPPET 2 here ===
# Adds tts_async() and generate_tts().
# Don't forget: also uncomment "=== STEP 2 WIRING ===" below.
# =========================================================


async def tts_async(text, voice_enum):
    """Streams audio chunks from Speechmatics TTS, returns path to a WAV file."""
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


def generate_tts(text, voice):
    """Sync wrapper so Streamlit (sync) can call the async Speechmatics client."""
    voice_enum = voice_mapping.get(voice)
    return asyncio.run(tts_async(text, voice_enum))


# =========================================================
# === STEP 3: IMAGE — paste SNIPPET 3 here ===
# Adds save_temp_image() and upload_image().
# Don't forget: also uncomment "=== STEP 3 WIRING ===" inside bot_reply().
# =========================================================

def save_temp_image(uploaded_file):
    """Write the Streamlit upload to a temp path so Gemini Files API can read it."""
    suffix = os.path.splitext(uploaded_file.name)[-1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.read())
        return tmp.name


def upload_image(uploaded_file):
    """Upload image to Gemini Files API, poll until processing is done, return file handle."""
    img_path = save_temp_image(uploaded_file)
    uploaded = genai_client.files.upload(file=img_path)

    while uploaded.state.name == "PROCESSING":
        time.sleep(1)
        uploaded = genai_client.files.get(name=uploaded.name)

    if uploaded.state.name == "FAILED":
        st.error("Image processing failed.")
        return None

    return uploaded


# -------------------------
# LLM (Google GenAI)
# -------------------------
def bot_reply(user_text, image_file=None):
    st.toast("🤖 Thinking...", icon="🧠")

    contents = []

    # === STEP 3 WIRING: send uploaded image to Gemini ===
    if image_file:
        uploaded = upload_image(image_file)
        if uploaded:
            contents.append(uploaded)

    if user_text:
        contents.append(user_text)

    history_text = ""
    for msg in st.session_state.messages[-6:]:
        history_text += f"{msg['role']}: {msg['text']}\n"

    contents.append(f"Conversation:\n{history_text}\nReply in under 30 words.")

    try:
        response = genai_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents
        )
        return response.text.strip()
    except Exception as e:
        return f"Error from GenAI: {e}"

# -------------------------
# CHAT HISTORY
# -------------------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["text"])
        if "image" in msg:
            st.image(msg["image"])
        if "audio" in msg:
            st.audio(msg["audio"], autoplay=False)

# -------------------------
# INPUT
# -------------------------
prompt = st.chat_input(
    "Type, speak, or upload image...",
    accept_audio=True,
    accept_file=True
)

if prompt:
    progress = st.progress(0)

    user_text = ""
    image_file = None

    # ---- Handle text ----
    if prompt.text:
        user_text = prompt.text.strip()

    # ---- Handle audio ----
    elif prompt.audio:
        with st.chat_message("user"):
            placeholder = st.empty()
            placeholder.write("🎤 Transcribing...")

        audio_bytes = prompt.audio.read()

        # === STEP 1 WIRING: transcribe audio when received ===
        user_text = transcribe(audio_bytes, progress)

        placeholder.write(user_text or "(STT not yet wired — paste SNIPPET 1)")

    # ---- Handle image file ----
    if prompt.files:
        for f in prompt.files:
            if f.type.startswith("image"):
                image_file = f
                break

    # ---- Display user message ----
    with st.chat_message("user"):
        if user_text:
            st.write(user_text)
        if image_file:
            st.image(image_file, caption="Uploaded Image")

    if not user_text and not image_file:
        st.toast("⚠️ No valid input", icon="⚠️")
        st.stop()

    progress.empty()

    user_msg = {"role": "user", "text": user_text}
    if image_file:
        user_msg["image"] = image_file
    st.session_state.messages.append(user_msg)

    # ---- Bot response ----
    with st.spinner("🤖 Thinking..."):
        reply = bot_reply(user_text, image_file=image_file)

    msg = {"role": "assistant", "text": reply}

    with st.chat_message("assistant"):
        st.write(reply)


       # === STEP 2 WIRING: speak the bot's reply ===
        if use_voice:
            with st.spinner("🔊 Generating audio..."):
                audio_path = generate_tts(reply, voice)
            st.audio(audio_path, autoplay=True)
            msg["audio"] = audio_path


    st.session_state.messages.append(msg)

    st.toast("✅ Done!", icon="🎉")
