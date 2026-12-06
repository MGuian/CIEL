# 🔷 C.I.E.L.
### Companion In Everyday Logic: An Agentic AI Study Buddy for Computer Engineering Students

C.I.E.L. is a chatbot built for Computer Engineering (CPE) students. It runs locally in your browser using Streamlit and uses the Google Gemini API as its brain. You can ask it CPE questions, paste code to fix or explain, or upload a PDF or DOCX and have it explain the file, quiz you on it, or turn it into a reviewer. Every conversation is saved, so you can come back to it later.

The project was built to assist students in understanding Computer Engineering topics and studying more effectively.

---

## ✨ Features

| Feature | Description |
|---|---|
| **CPE Q&A** | Explains theories and concepts, from digital logic to computer architecture, at the level you need |
| **Code Help** | Writes, debugs, explains, and improves code. A built-in static check (Python, C/C++, Java, JavaScript, Verilog) runs on pasted code first. Your code is never executed |
| **PDF and DOCX Reading** | Upload files and ask questions about them. Answers cite the file name and page |
| **Study Materials** | Generates quizzes (with answer key), reviewers, and summaries from a file or a topic |
| **Verified Citations** | Uses Google Search grounding to attach numbered source links. If no source can be verified, it tells you |
| **Multiple Saved Chats** | Every chat is stored in a local SQLite database and listed in the sidebar |
| **Profanity Guardrail** | Messages with profanity get a polite reply and are never sent to the AI |
| **Graceful Errors** | Missing API key, bad files, quota limits, and network problems all show clear messages instead of crashing |

---

## 🗂️ Project Structure

```
CIEL/
├── src/
│   ├── app.py                 # Streamlit entry point
│   ├── ui.py                  # Sidebar, start screen, message display
│   ├── services.py            # Uploads, chat history, export
│   ├── styles.py              # Black and blue theme with grid background
│   ├── inline_rename.py       # Double-click rename in the sidebar
│   └── assets/icon.png
├── agents/
│   ├── ciel_agent.py          # Gemini connection and tool flow
│   └── guardrails.py          # Profanity checks
├── tools/
│   ├── file_processor.py      # PDF and DOCX reading
│   ├── code_analyzer.py       # Static code checks
│   ├── study_tools.py         # Quiz, reviewer, flashcard formats
│   ├── citations.py           # Source links and unverified notice
│   └── profanity_filter.py
├── database/
│   └── db.py                  # SQLite storage (ciel.db is created on first run)
├── uploads/                   # Uploaded files, one folder per chat
├── config/
│   ├── settings.py            # Reads settings from .env
│   └── profanity_words.txt    # Editable word list
├── tests/                     # Automated tests
├── .streamlit/config.toml     # Theme and upload limit
├── skill.md                   # The agent's identity, role, and behavior rules
├── Guide.md                   # Setup guide
├── .env.example               # Template for your settings
├── requirements.txt
└── README.md
```

---

## ⚙️ Requirements

- **Python 3.10 or newer**
- A free **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey)
- An internet connection (the AI runs in the cloud)

### Python Packages

| Package | Used for |
|---|---|
| `streamlit` | The web interface |
| `google-genai` | Talking to Gemini |
| `python-dotenv` | Reading your `.env` file |
| `pypdf` | Reading PDF files |
| `python-docx` | Reading DOCX files |
| `cryptography` | Opening encrypted PDFs |

---

## 🔧 Configuration

Copy `.env.example` to `.env` and fill in your key:

```bash
cp .env.example .env        # Windows: copy .env.example .env
```

```
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_TEMPERATURE=0.4
CIEL_USE_SEARCH_GROUNDING=true
CIEL_MAX_UPLOAD_MB=10
```

| Setting | Purpose |
|---|---|
| `GEMINI_API_KEY` | Your Gemini API key (required) |
| `GEMINI_MODEL` | Which Gemini model to use |
| `GEMINI_TEMPERATURE` | Lower is more precise, higher is more creative |
| `CIEL_USE_SEARCH_GROUNDING` | Turns Google Search source links on or off |
| `CIEL_MAX_UPLOAD_MB` | Maximum size per uploaded file |

The other optional settings (context size, history length, storage paths) are listed in `.env.example`. If you change `CIEL_MAX_UPLOAD_MB`, also update `maxUploadSize` in `.streamlit/config.toml`.

---

## 🚀 Running the Project

```bash
streamlit run src/app.py
```

or try

```bash
python -m streamlit run src/app.py
```

Streamlit opens the app at `http://localhost:8501`. Always start it from the project root folder so the theme loads. Stop it with `Ctrl + C` in the terminal.

---

## 💬 Chatting with C.I.E.L.

Type what you need in the message box. Example inputs:

```
Explain the difference between microcontroller and microcomputer
fix this code ...
Create a 10-item quiz on number systems
Make a reviewer from this file
Compare RISC and CISC architectures with references
```

To attach a file, click the **+** button in the message box and choose a PDF or DOCX.

Tip: wrap pasted code in triple backticks with the language name (like ` ```python `) so the static check can run.

---

## 🧠 How C.I.E.L. Works

1. You send a message, with or without a file.
2. The **guardrail** checks for profanity. If found, a polite reply is shown and nothing is sent to the AI.
3. The **tools** prepare your request: pasted code gets a static check, quiz and reviewer requests get strict formats, and uploaded files are added as context.
4. The message goes to **Gemini**, with `skill.md` as the agent's instructions and Google Search grounding for sources.
5. The answer streams into the chat with numbered source links. If no source could be verified, an "Unverified" note appears.
6. The conversation is saved to the local database and appears in the sidebar.

---

## ⚠️ Notes & Limitations

- Scanned PDFs (images of text) cannot be read. Run OCR on them first.
- Each file can be up to 10 MB, and each chat can hold up to 10 files.
- The static code check finds common mistakes but does not run your code and is not proof that it works.
- Free Gemini keys have daily and per-minute limits. If search quota runs out, C.I.E.L. retries once without search.
- Always check references before putting them in a report, even when source links are shown.
- Restart the app after changing an existing key in `.env`.
- Chats and files are stored on your computer only. Your messages and the text of the current chat's files are sent to Gemini.

---

## 🔐 Security Reminder

`GEMINI_API_KEY` is a sensitive credential. It is stored only in `.env`, which is already listed in `.gitignore`:

```
# .gitignore
.env
database/*.db
uploads/*
```

Never share your `.env` file or post screenshots that show your key. If a key is ever exposed, revoke it in Google AI Studio and create a new one.

---

## 📄 License

This project is for personal and academic use. Modify and extend freely.
