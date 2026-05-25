# Week 7 Project

Two labs you'll build this week:

| Lab | Folder | What you'll build |
|---|---|---|
| **Vault-AI** | `Vault-AI/` | A banking MCP server (FastMCP) + a LangGraph ReAct agent with a Streamlit UI that calls it. |
| **Voice-AI-Bot** | `Voice-AI-Bot/` | A multimodal Streamlit chatbot powered by Google Gemini, with Speechmatics STT and TTS. |

Both labs share **one** virtual environment and **one** `requirements.txt`.

---

## 1. Prerequisites

- Python 3.10+ (3.12 recommended)
- `ffmpeg` on your PATH (needed by Voice-AI-Bot):
  - macOS: `brew install ffmpeg`
  - Linux: `sudo apt install ffmpeg`
  - Windows: <https://ffmpeg.org/download.html>
  - Verify: `ffmpeg -version`

You'll also need API keys (all have free tiers):
- **Groq** — for the LangGraph agent's LLM. <https://console.groq.com/keys>
- **Google AI Studio (GenAI)** — for Gemini. <https://aistudio.google.com/app/apikey>
- **Speechmatics** — for STT/TTS. <https://portal.speechmatics.com/>

---

## 2. One-shot setup

From the project root:

```bash
./setup.sh
```

(Use `./setup.sh uv` if you have [`uv`](https://github.com/astral-sh/uv) installed — it's much faster.)

This creates `.venv/` and installs everything in `requirements.txt`.

Then create your `.env`:

```bash
cp .env.example .env
```

Open `.env` and paste in your API keys.

---

## 3. Run the labs

In **every new terminal**, activate the environment first:

```bash
source .venv/bin/activate
```

### Vault-AI (two terminals)

**Terminal 1 — start the MCP server:**
```bash
cd Vault-AI/MCP-Server
python banking_mcp_lab.py
```

**Terminal 2 — start the agent UI:**
```bash
cd Vault-AI/Agent-Client
streamlit run app.py
```

### Voice-AI-Bot (one terminal)

```bash
cd Voice-AI-Bot
streamlit run voice_bot_lab.py
```

For each lab, follow the `snippets.txt` file inside the folder and paste the snippets into the matching `=== STEP N ===` markers in the scaffold.

Each folder also has a `run_commands.txt` with the exact commands in case you need them again.

---

## 4. Project layout

```
Week7_Project/
├── README.md
├── requirements.txt        # shared by both labs
├── setup.sh                # creates .venv and installs deps
├── .env.example            # copy to .env and fill in your keys
│
├── Vault-AI/
│   ├── MCP-Server/         # paste snippets into banking_mcp_lab.py
│   │   ├── banking_mcp_lab.py
│   │   ├── snippets.txt
│   │   ├── bank_data.db
│   │   └── run_commands.txt
│   └── Agent-Client/       # already built; just run it
│       ├── app.py
│       ├── agent.py
│       ├── config.py
│       ├── multimodal.py
│       ├── files/
│       └── run_commands.txt
│
└── Voice-AI-Bot/           # paste snippets into voice_bot_lab.py
    ├── voice_bot_lab.py
    ├── snippets.txt
    └── run_commands.txt
```

---

## 5. Troubleshooting

- **`Could not find .env file...`** — You haven't created `.env` yet. Run `cp .env.example .env` and fill it in.
- **`GROQ_API_KEY is missing...`** — Your `.env` exists but the key value is blank or wrong.
- **`Port 5173 in use`** (Vault-AI) — Another MCP server is already running. Stop it first: `lsof -i :5173`.
- **`ffmpeg: command not found`** — Install ffmpeg using the commands in section 1.
- **`401 Unauthorized` from Speechmatics** — Your `SPEECHMATICS_API_KEY` in `.env` is wrong or expired.

Happy hacking! 🚀
