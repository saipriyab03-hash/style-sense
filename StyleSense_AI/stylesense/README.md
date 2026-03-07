# ✦ StyleSense — Generative AI Fashion Recommendation System

> FastAPI · Gemini · Groq · HuggingFace · IBM Watsonx

---

## 🖥️ Local Setup in VSCode — Step by Step

### STEP 1 — Open Project in VSCode

1. Unzip `stylesense.zip`
2. Open VSCode → **File → Open Folder** → select the `stylesense` folder

---

### STEP 2 — Open Terminal in VSCode

Press `` Ctrl + ` `` (backtick) to open the integrated terminal.

---

### STEP 3 — Create Python Virtual Environment

```bash
python -m venv venv
```

---

### STEP 4 — Activate the Virtual Environment

**Windows (CMD / PowerShell):**
```bash
venv\Scripts\activate
```

**macOS / Linux:**
```bash
source venv/bin/activate
```

> ✅ You'll see `(venv)` appear at the start of the terminal prompt when it's active.

---

### STEP 5 — Install All Dependencies

```bash
pip install -r requirements.txt
```

---

### STEP 6 — Add Your API Keys

Open `.env` in VSCode and fill in your keys:

```env
GEMINI_API_KEY=AIza...your_key_here
GROQ_API_KEY=gsk_...your_key_here
HF_API_KEY=hf_...your_key_here
IBM_API_KEY=...your_key_here
IBM_PROJECT_ID=...your_project_id
```

#### 🔑 Free API Keys:
| Service | Get Key |
|---------|---------|
| **Google Gemini** | https://aistudio.google.com/app/apikey |
| **Groq** (fast LLM) | https://console.groq.com/keys |
| **HuggingFace** | https://huggingface.co/settings/tokens |
| **IBM Watsonx** | https://dataplatform.cloud.ibm.com/ |

> 💡 **The app works without any API keys** — all features fall back to demo data so you can test the full UI immediately.

---

### STEP 7 — Start the Server

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

---

### STEP 8 — Open in Browser

```
http://localhost:8000
```

---

## 📁 Project Structure

```
stylesense/
├── main.py                  # FastAPI backend — all routes & AI logic
├── requirements.txt         # Python dependencies
├── .env                     # API keys (keep private!)
├── templates/
│   └── index.html           # Frontend UI
└── static/
    ├── css/
    │   └── style.css        # Dark editorial stylesheet
    └── js/
        └── app.js           # Frontend JavaScript
```

---

## 🤖 AI Services Used

| Service | Purpose | Fallback |
|---------|---------|---------|
| **Google Gemini** | Outfit recommendations + Image analysis (Vision) | ✓ Demo data |
| **Groq** | Fast chat + recommendations (Llama 3) | ✓ Demo data |
| **HuggingFace** | Style tag classification (BART zero-shot) + image labels | ✓ Demo data |
| **IBM Watsonx** | Text generation fallback (Granite) | ✓ Demo data |

**Provider Priority:** Gemini → Groq → IBM Watsonx → Demo fallback

---

## 🌐 API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| `GET` | `/` | Web interface |
| `POST` | `/api/recommend` | AI outfit recommendations |
| `POST` | `/api/analyze-image` | Gemini Vision / HF image analysis |
| `POST` | `/api/trend-insights` | AI fashion trend intelligence |
| `POST` | `/api/chat` | Conversational AI stylist |
| `POST` | `/api/hf-style-tags` | HuggingFace zero-shot style classification |
| `GET` | `/api/status` | AI service availability check |

---

## ✨ Features

- **Outfit Recommender** — 7-parameter style profile → full curated outfit
- **Image Style Analyzer** — Upload photo → AI visual style score + tips
- **HuggingFace Tags** — Type your vibe → zero-shot AI style tags
- **Trend Intelligence** — Category-filtered fashion trend cards
- **AI Stylist Chat** — Full conversational fashion advisor
- **Live AI Status Panel** — Shows which AI services are connected
- **Multi-provider fallback** — Seamlessly switches between AI providers

---

## 🔧 Useful Terminal Commands

```bash
# Run on different port
uvicorn main:app --reload --port 8080

# View auto-generated API docs
# http://localhost:8000/docs

# Deactivate virtual environment
deactivate

# Reinstall all packages
pip install -r requirements.txt --force-reinstall

# Check Python version
python --version
```

---

## ❓ Troubleshooting

| Problem | Fix |
|---------|-----|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` with venv active |
| `Port already in use` | Use `--port 8080` instead |
| `API key invalid` | Double-check `.env` — no quotes needed around keys |
| `Images not showing` | Make sure `static/` folder exists |
| Slow responses | Normal — AI APIs can take 2–5 seconds |

---

## 📖 Auto-generated Docs

FastAPI generates interactive API documentation automatically:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
