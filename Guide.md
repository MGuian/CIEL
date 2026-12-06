# 🔷 C.I.E.L. Setup Guide

This guide walks you through installing and running C.I.E.L. on your computer, step by step.

---

## What You Need

| Requirement | Details |
|---|---|
| **Python** | Version 3.10 or newer. Check with `python --version` |
| **pip** | Comes with Python. Check with `pip --version` |
| **Gemini API key** | Free from [Google AI Studio](https://aistudio.google.com/apikey) |
| **Internet connection** | The AI runs on Google's servers |
| **Code editor** *(optional)* | VS Code is recommended |
| **Web browser** | Any modern browser (Chrome, Edge, Firefox) |

Don't have Python? Download it from https://www.python.org/downloads/ and, on Windows, tick **"Add Python to PATH"** during install.

---

## Packages to Install

All packages are listed in `requirements.txt`:

| Package | Version | Used for |
|---|---|---|
| `streamlit` | 1.45.0 or newer | The web interface |
| `google-genai` | 1.20.0 or newer | Talking to Gemini |
| `python-dotenv` | 1.0.1 or newer | Reading your `.env` file |
| `pypdf` | 5.0.0 or newer | Reading PDF files |
| `python-docx` | 1.1.2 or newer | Reading DOCX files |
| `cryptography` | 42.0.0 or newer | Opening encrypted PDFs |

---

## Get Your Gemini API Key

1. Go to https://aistudio.google.com/apikey and sign in with a Google account.
2. Click **Create API key**.
3. Copy the key. Keep it private.

---

## Add Your API Key

1. Copy the template file to create your private settings file:

   ```bash
   cp .env.example .env          # Windows Command Prompt: copy .env.example .env
   ```

2. Open `.env` and replace the placeholder with your key:

   ```
   GEMINI_API_KEY=paste_your_key_here
   ```

3. Save the file.

### Optional settings in `.env`

| Setting | Default | Meaning |
|---|---|---|
| `GEMINI_MODEL` | `gemini-2.5-flash` | Which Gemini model to use |
| `GEMINI_TEMPERATURE` | `0.4` | Lower is more precise, higher is more creative |
| `CIEL_USE_SEARCH_GROUNDING` | `true` | Adds Google Search source links to answers |
| `CIEL_MAX_UPLOAD_MB` | `10` | Largest file you can upload |
| `CIEL_MAX_CONTEXT_CHARS` | `150000` | How much file text is sent to the AI |
| `CIEL_MAX_HISTORY_MESSAGES` | `30` | How many past messages the AI sees |
| `CIEL_MAX_INPUT_CHARS` | `8000` | Longest message you can type |

If you change `CIEL_MAX_UPLOAD_MB`, also change `maxUploadSize` in `.streamlit/config.toml` to the same number.

---

## Run C.I.E.L.

From the project root folder:

```bash
streamlit run src/app.py
```

If this command doesn't work use:

```bash
python -m streamlit run src/app.py
```

Your browser opens at `http://localhost:8501`. If it doesn't, open that address yourself.

To stop the app, press `Ctrl + C` in the terminal.

> Always start the app from the project root so the black and blue theme loads correctly.

---

## Check That It Works

1. You should see the **C.I.E.L.** logo and a message box in the middle of the page.
2. Type: `Explain what Digital Signal Processing.` and press Enter.
3. An answer should appear, and the chat should show up in the sidebar under **Chats**.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognized | Reinstall Python and tick "Add Python to PATH", or try `py` instead of `python` |
| `streamlit` is not recognized | Activate your virtual environment, or run `python -m streamlit run src/app.py` |
| Setup screen asks for the API key | Make sure `.env` exists (not `.env.example`), contains your key, and you restarted the app |
| "Gemini rejected the API key" | Check the key for typos or extra spaces, or create a new one |
| Quota or rate limit message | Wait a minute, check your limits in Google AI Studio, or try or try other Model. |
| "Could not reach Gemini" | Check your internet connection |
| "No selectable text found" for a PDF | The PDF is a scan of images. Run OCR on it first |
| File will not upload | Only PDF and DOCX files under 10 MB are accepted, up to 10 files per chat |
| Theme looks wrong | Stop the app and start it again from the project root folder |
| Changed `.env` but nothing happened | Stop the app with `Ctrl + C` and run it again |

---

## Run the Tests (Optional)

```bash
pip install pytest
python -m pytest
```

All tests should pass.

---

## Keep Your Key Safe

- Never share your `.env` file or post screenshots that show your key.
- `.env` is already listed in `.gitignore`, so it is not uploaded to GitHub.
- If a key is ever exposed, revoke it at https://aistudio.google.com/apikey and create a new one.
