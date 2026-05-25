"""
app.py  —  Streamlit UI. No business logic here.
"""

# import patches  # must be first — blocks torch/transformers before langchain loads
import json
import streamlit as st
from langchain_core.messages import HumanMessage

from agent import run_agent

st.set_page_config(page_title="Vault AI", page_icon="🏦", layout="centered")
st.title("🏦 Vault AI - Powered by Banking MCP")
st.caption(f"ReAct agent · FastMCP")

# ── Session state ──────────────────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history   = []   # [{role, content, tool_calls}]
if "lg_messages" not in st.session_state:
    st.session_state.lg_messages = []

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Quick prompts")
    for prompt in [
        "Show balance for Farhan",
        "transfer 5000 from Dania to Muesum",
        "Show last 5 Transactions for Dnia",
    ]:
        if st.button(prompt, use_container_width=True):
            st.session_state["_quick"] = prompt
            st.rerun()

    st.divider()
    if st.button("Clear chat", use_container_width=True):
        st.session_state.history     = []
        st.session_state.lg_messages = []
        st.rerun()

    # --- MULTIMODAL (Voice) UI ---
    # Comment out to disable voice feature entirely
    # st.divider()
    # st.header("Voice Settings")
    # try:
    #     from multimodal import voice_mapping
    #     selected_voice = st.selectbox("Select Voice", options=list(voice_mapping.keys()))
    #     use_voice = st.toggle("🔊 Enable Voice Reply", value=True)
    # except ImportError:
    #     selected_voice = None
    #     use_voice = False
    # -----------------------------

# ── Render history ─────────────────────────────────────────────────────────────
for entry in st.session_state.history:
    with st.chat_message(entry["role"]):
        # XAI expanders — one per tool call, shown before the response
        for tc in entry.get("tool_calls", []):
            with st.expander(f"🔧 `{tc['name']}`", expanded=False):
                c1, c2 = st.columns(2)
                c1.markdown("**Input**")
                c1.code(json.dumps(tc["args"],   indent=2), language="json")
                c2.markdown("**Output**")
                c2.code(json.dumps(tc["result"], indent=2), language="json")
        if entry["content"]:
            st.markdown(entry["content"])

        # --- MULTIMODAL (Voice) AUDIO PLAYBACK ---
        # if entry.get("audio"):
        #     st.audio(entry["audio"], autoplay=False)
        # -----------------------------------------
# ── Input ──────────────────────────────────────────────────────────────────────
# --- MULTIMODAL (Voice) INPUT ---
# Remove accept_audio=True to disable microphone input
prompt = st.chat_input("Ask about accounts, transfers, spending, loans…", accept_audio=False)
user_input = None

if "_quick" in st.session_state:
    user_input = st.session_state.pop("_quick")
elif prompt:
    if isinstance(prompt, str):
        user_input = prompt
    elif getattr(prompt, "text", None):
        user_input = prompt.text.strip()
    elif getattr(prompt, "audio", None):
        with st.chat_message("user"):
            with st.spinner("🎤 Transcribing..."):
                try:
                    from multimodal import transcribe
                    audio_bytes = prompt.audio.read()
                    user_input = transcribe(audio_bytes)
                except Exception as e:
                    st.error(f"Transcription failed: {e}")
                    user_input = None
# --------------------------------

if user_input:
    st.session_state.history.append({"role": "user", "content": user_input, "tool_calls": []})
    st.session_state.lg_messages.append(HumanMessage(content=user_input))

    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            try:
                out = run_agent(st.session_state.lg_messages)
                st.session_state.lg_messages = out["all_messages"]

                for tc in out["tool_calls"]:
                    with st.expander(f"🔧 `{tc['name']}`", expanded=False):
                        c1, c2 = st.columns(2)
                        c1.markdown("**Input**")
                        c1.code(json.dumps(tc["args"],   indent=2), language="json")
                        c2.markdown("**Output**")
                        c2.code(json.dumps(tc["result"], indent=2), language="json")

                st.markdown(out["ai_text"])

                # --- MULTIMODAL (Voice) OUTPUT ---
                # audio_path = None
                # if use_voice and selected_voice:
                #     with st.spinner("🔊 Generating audio..."):
                #         try:
                #             from multimodal import generate_tts
                #             audio_path = generate_tts(out["ai_text"], selected_voice)
                #             st.audio(audio_path, autoplay=True)
                #         except Exception as e:
                #             st.error(f"TTS failed: {e}")
                # ---------------------------------

                st.session_state.history.append({
                    "role":       "assistant",
                    "content":    out["ai_text"],
                    "tool_calls": out["tool_calls"],
                })
                # st.session_state.history.append({"audio": audio_path})

            except Exception as e:
                msg = f"⚠️ {e}"
                st.error(msg)
                st.session_state.history.append({"role": "assistant", "content": msg, "tool_calls": []})