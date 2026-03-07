"""
StyleSense — Generative AI Fashion Recommendation System
Technologies: FastAPI · Gemini · Groq · HuggingFace · IBM Watsonx
"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
import google.generativeai as genai
from groq import Groq
import httpx
import base64
import os
import json
import re
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="StyleSense AI",
    description="Generative AI-Powered Fashion Recommendation System",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ── API Keys ────────────────────────────────────────────────────────────────
GEMINI_API_KEY      = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY        = os.getenv("GROQ_API_KEY", "")
HF_API_KEY          = os.getenv("HF_API_KEY", "")            # HuggingFace
IBM_API_KEY         = os.getenv("IBM_API_KEY", "")            # IBM Watsonx
IBM_PROJECT_ID      = os.getenv("IBM_PROJECT_ID", "")
IBM_URL             = os.getenv("IBM_URL", "https://us-south.ml.cloud.ibm.com")

# ── Init clients ────────────────────────────────────────────────────────────
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None


# ═══════════════════════════════════════════════════════════════════════════
#  HELPER: clean JSON from AI responses
# ═══════════════════════════════════════════════════════════════════════════
def extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text, flags=re.IGNORECASE)
    text = re.sub(r"```$", "", text.strip())
    text = text.strip()
    return json.loads(text)


# ═══════════════════════════════════════════════════════════════════════════
#  AI PROVIDER WRAPPERS
# ═══════════════════════════════════════════════════════════════════════════

async def call_gemini(prompt: str, image_data: bytes = None, mime_type: str = None) -> str:
    """Call Google Gemini (text or vision)."""
    if not GEMINI_API_KEY:
        raise ValueError("No Gemini key")
    model = genai.GenerativeModel("gemini-1.5-flash")
    if image_data:
        b64 = base64.b64encode(image_data).decode()
        response = model.generate_content([
            {"mime_type": mime_type or "image/jpeg", "data": b64},
            prompt
        ])
    else:
        response = model.generate_content(prompt)
    return response.text


async def call_groq(prompt: str, system: str = "", model: str = "llama3-8b-8192") -> str:
    """Call Groq LLM inference."""
    if not groq_client:
        raise ValueError("No Groq key")
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    res = groq_client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.7,
        max_tokens=1500
    )
    return res.choices[0].message.content


async def call_huggingface(payload: dict, model_id: str) -> dict:
    """Call HuggingFace Inference API."""
    if not HF_API_KEY:
        raise ValueError("No HuggingFace key")
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"https://api-inference.huggingface.co/models/{model_id}",
            headers={"Authorization": f"Bearer {HF_API_KEY}"},
            json=payload
        )
        r.raise_for_status()
        return r.json()


async def call_ibm_watsonx(prompt: str) -> str:
    """Call IBM Watsonx.ai text generation."""
    if not IBM_API_KEY or not IBM_PROJECT_ID:
        raise ValueError("No IBM keys")
    # Get IAM token
    async with httpx.AsyncClient(timeout=30) as client:
        token_res = await client.post(
            "https://iam.cloud.ibm.com/identity/token",
            data={
                "apikey": IBM_API_KEY,
                "grant_type": "urn:ibm:params:oauth:grant-type:apikey"
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        token_res.raise_for_status()
        iam_token = token_res.json()["access_token"]

        # Call Watsonx
        gen_res = await client.post(
            f"{IBM_URL}/ml/v1/text/generation?version=2023-05-29",
            headers={
                "Authorization": f"Bearer {iam_token}",
                "Content-Type": "application/json"
            },
            json={
                "model_id": "ibm/granite-13b-instruct-v2",
                "project_id": IBM_PROJECT_ID,
                "input": prompt,
                "parameters": {
                    "decoding_method": "greedy",
                    "max_new_tokens": 800,
                    "temperature": 0.7
                }
            }
        )
        gen_res.raise_for_status()
        return gen_res.json()["results"][0]["generated_text"]


async def ai_generate(prompt: str, expect_json: bool = True) -> dict | str:
    """
    Try AI providers in priority order:
    1. Gemini  2. Groq  3. IBM Watsonx  4. Demo fallback
    """
    raw = None
    provider_used = "demo"

    for provider, fn in [
        ("Gemini", lambda: call_gemini(prompt)),
        ("Groq",   lambda: call_groq(prompt)),
        ("IBM",    lambda: call_ibm_watsonx(prompt)),
    ]:
        try:
            raw = await fn()
            provider_used = provider
            break
        except Exception as e:
            print(f"[{provider}] skipped: {e}")

    if not expect_json:
        return raw or "", provider_used

    if raw:
        try:
            return extract_json(raw), provider_used
        except Exception as e:
            print(f"JSON parse failed ({provider_used}): {e}\nRaw: {raw[:300]}")

    return None, provider_used


# ═══════════════════════════════════════════════════════════════════════════
#  ROUTES
# ═══════════════════════════════════════════════════════════════════════════

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# ── /api/recommend ───────────────────────────────────────────────────────
@app.post("/api/recommend")
async def get_recommendations(
    style_preference: str = Form(...),
    occasion:         str = Form(...),
    body_type:        str = Form(...),
    color_preference: str = Form(...),
    budget:           str = Form(...),
    season:           str = Form(...),
    gender:           str = Form(...)
):
    prompt = f"""
You are StyleSense, an expert AI fashion stylist. Provide personalized fashion recommendations.

User Profile:
- Gender: {gender}
- Style: {style_preference}
- Occasion: {occasion}
- Body Type: {body_type}
- Color Preference: {color_preference}
- Budget: {budget}
- Season: {season}

Respond ONLY with valid JSON — no markdown, no preamble:
{{
  "outfit_title": "Creative outfit name",
  "outfit_description": "Detailed 2-sentence outfit description",
  "items": [
    {{"category": "Top",       "item": "...", "description": "...", "color": "...", "price_range": "$XX–$XX"}},
    {{"category": "Bottom",    "item": "...", "description": "...", "color": "...", "price_range": "$XX–$XX"}},
    {{"category": "Shoes",     "item": "...", "description": "...", "color": "...", "price_range": "$XX–$XX"}},
    {{"category": "Accessory", "item": "...", "description": "...", "color": "...", "price_range": "$XX–$XX"}}
  ],
  "styling_tips": ["tip 1", "tip 2", "tip 3"],
  "trend_insight": "One sentence about current trend context",
  "color_palette": ["#hex1", "#hex2", "#hex3"],
  "confidence_score": 92,
  "alternative_options": ["alternative 1", "alternative 2"],
  "ai_provider": "Gemini"
}}
"""

    data, provider = await ai_generate(prompt)

    if not data:
        data = _demo_outfit(gender, style_preference, occasion, color_preference, season, budget)
        provider = "demo"

    data["ai_provider"] = provider
    return JSONResponse(content=data)


# ── /api/analyze-image ───────────────────────────────────────────────────
@app.post("/api/analyze-image")
async def analyze_image(file: UploadFile = File(...)):
    image_data = await file.read()
    raw = None
    provider = "demo"

    # Gemini Vision (best for image analysis)
    if GEMINI_API_KEY:
        try:
            vision_prompt = """Analyze this fashion image. Respond ONLY with valid JSON:
{
  "analysis": "2-sentence overall style assessment",
  "detected_items": ["item1", "item2", "item3", "item4"],
  "style_tags": ["tag1", "tag2", "tag3", "tag4"],
  "color_analysis": "Description of color palette",
  "occasion_suitability": ["occasion1", "occasion2"],
  "suggestions": ["suggestion 1", "suggestion 2", "suggestion 3"],
  "style_score": 82
}"""
            raw_text = await call_gemini(vision_prompt, image_data, file.content_type)
            raw = extract_json(raw_text)
            provider = "Gemini Vision"
        except Exception as e:
            print(f"Gemini Vision error: {e}")

    # HuggingFace image classification fallback
    if not raw and HF_API_KEY:
        try:
            b64 = base64.b64encode(image_data).decode()
            hf_result = await call_huggingface(
                {"inputs": b64},
                "google/vit-base-patch16-224"
            )
            labels = [r["label"] for r in hf_result[:5]] if isinstance(hf_result, list) else []
            raw = {
                "analysis": "AI identified key visual elements in your outfit. Style analysis is based on detected visual patterns.",
                "detected_items": labels or ["Outfit", "Clothing", "Fashion item"],
                "style_tags": ["Casual", "Contemporary", "Street-ready"],
                "color_analysis": "Varied color composition detected in the uploaded image.",
                "occasion_suitability": ["Casual outings", "Everyday wear"],
                "suggestions": [
                    "Consider accessorizing to elevate the look",
                    "Try layering for added dimension",
                    "Match footwear to the dominant color"
                ],
                "style_score": 75
            }
            provider = "HuggingFace"
        except Exception as e:
            print(f"HuggingFace error: {e}")

    if not raw:
        raw = {
            "analysis": "Your outfit shows a cohesive personal style. Add your API keys for detailed AI analysis.",
            "detected_items": ["Top", "Bottom", "Footwear", "Accessories"],
            "style_tags": ["Modern", "Casual", "On-trend"],
            "color_analysis": "Well-coordinated color palette observed.",
            "occasion_suitability": ["Casual", "Everyday"],
            "suggestions": [
                "Configure Gemini API key for detailed image analysis",
                "Accessorize to complete the look",
                "Consider tonal coordination"
            ],
            "style_score": 78
        }
        provider = "demo"

    raw["ai_provider"] = provider
    return JSONResponse(content=raw)


# ── /api/trend-insights ──────────────────────────────────────────────────
@app.post("/api/trend-insights")
async def get_trend_insights(
    category: str = Form("general"),
    season:   str = Form("current")
):
    prompt = f"""
You are a fashion trend analyst. Provide {season} season trend insights for {category} fashion.
Respond ONLY with valid JSON:
{{
  "trends": [
    {{"trend_name": "...", "description": "...", "key_pieces": ["piece1","piece2"], "popularity_score": 92}},
    {{"trend_name": "...", "description": "...", "key_pieces": ["piece1","piece2"], "popularity_score": 85}},
    {{"trend_name": "...", "description": "...", "key_pieces": ["piece1","piece2"], "popularity_score": 78}}
  ],
  "must_have_colors": ["color1","color2","color3","color4"],
  "key_silhouettes": ["silhouette1","silhouette2","silhouette3"],
  "trending_brands": ["brand1","brand2","brand3"],
  "season_overview": "2-sentence season overview"
}}
"""

    data, provider = await ai_generate(prompt)

    if not data:
        data = _demo_trends(category)
        provider = "demo"

    data["ai_provider"] = provider
    return JSONResponse(content=data)


# ── /api/chat ────────────────────────────────────────────────────────────
@app.post("/api/chat")
async def chat_with_stylist(message: str = Form(...)):
    system = (
        "You are StyleSense, a friendly, knowledgeable AI fashion stylist. "
        "Help users with outfit ideas, style advice, trends, and fashion tips. "
        "Be warm, encouraging, and specific. Keep responses to 2–3 sentences."
    )

    raw, provider = None, "demo"

    # Groq preferred for chat (fast)
    if groq_client:
        try:
            raw = await call_groq(message, system=system)
            provider = "Groq"
        except Exception as e:
            print(f"Groq chat error: {e}")

    if not raw and GEMINI_API_KEY:
        try:
            raw = await call_gemini(f"{system}\n\nUser: {message}")
            provider = "Gemini"
        except Exception as e:
            print(f"Gemini chat error: {e}")

    if not raw and IBM_API_KEY:
        try:
            raw = await call_ibm_watsonx(f"{system}\n\nUser: {message}\nStyleSense:")
            provider = "IBM Watsonx"
        except Exception as e:
            print(f"IBM chat error: {e}")

    if not raw:
        raw = (
            "I'm StyleSense AI! Add your API keys in the .env file to enable "
            "full AI-powered chat. I'm here to help with outfit ideas, "
            "styling tips, and trend insights! ✨"
        )
        provider = "demo"

    return JSONResponse(content={"response": raw, "ai_provider": provider})


# ── /api/hf-sentiment ────────────────────────────────────────────────────
@app.post("/api/hf-style-tags")
async def hf_style_tags(description: str = Form(...)):
    """HuggingFace zero-shot classification for style tagging."""
    if not HF_API_KEY:
        return JSONResponse(content={
            "tags": ["Casual", "Modern", "Versatile"],
            "note": "Add HF_API_KEY for real AI classification"
        })
    try:
        result = await call_huggingface(
            {
                "inputs": description,
                "parameters": {
                    "candidate_labels": [
                        "minimalist", "streetwear", "formal", "bohemian",
                        "sporty", "vintage", "luxury", "casual", "romantic", "edgy"
                    ]
                }
            },
            "facebook/bart-large-mnli"
        )
        top = sorted(
            zip(result.get("labels", []), result.get("scores", [])),
            key=lambda x: x[1], reverse=True
        )[:4]
        return JSONResponse(content={
            "tags": [t[0].title() for t in top],
            "scores": {t[0]: round(t[1], 3) for t in top},
            "ai_provider": "HuggingFace"
        })
    except Exception as e:
        return JSONResponse(content={"tags": ["Modern", "Casual"], "error": str(e)})


# ── /api/status ──────────────────────────────────────────────────────────
@app.get("/api/status")
async def api_status():
    return JSONResponse(content={
        "gemini":      bool(GEMINI_API_KEY),
        "groq":        bool(GROQ_API_KEY),
        "huggingface": bool(HF_API_KEY),
        "ibm":         bool(IBM_API_KEY and IBM_PROJECT_ID),
    })


# ═══════════════════════════════════════════════════════════════════════════
#  DEMO FALLBACK DATA
# ═══════════════════════════════════════════════════════════════════════════

def _demo_outfit(gender, style, occasion, color, season, budget):
    return {
        "outfit_title": f"The {style} {occasion} Edit",
        "outfit_description": (
            f"A curated {style.lower()} ensemble crafted for {occasion.lower()} occasions "
            f"during {season}, tailored to complement your {color.lower()} preference."
        ),
        "items": [
            {"category": "Top",       "item": "Premium Cotton Shirt",   "description": "Clean, structured silhouette", "color": "White",          "price_range": "$45–$80"},
            {"category": "Bottom",    "item": "Slim-Fit Trousers",      "description": "Tapered for a refined look",  "color": color,            "price_range": "$60–$100"},
            {"category": "Shoes",     "item": "Leather Loafers",        "description": "Polished yet understated",    "color": "Tan Brown",       "price_range": "$120–$200"},
            {"category": "Accessory", "item": "Minimalist Watch",       "description": "Steel case, leather strap",  "color": "Silver / Brown",  "price_range": "$80–$150"},
        ],
        "styling_tips": [
            f"Layer strategically for {season} weather transitions",
            "Tuck in the shirt for a polished, elongated silhouette",
            "Invest in quality basics — they anchor any wardrobe"
        ],
        "trend_insight": f"The {style.lower()} aesthetic is defining this season, with designers championing elevated simplicity.",
        "color_palette": ["#C9A87C", "#2C3E50", "#ECF0F1"],
        "confidence_score": 88,
        "alternative_options": [
            "Swap trousers for dark chinos for a casual Friday feel",
            "Add a structured blazer for formal escalation"
        ]
    }


def _demo_trends(category):
    return {
        "trends": [
            {"trend_name": "Quiet Luxury",      "description": "Understated elegance with premium fabrics and zero branding.",  "key_pieces": ["Cashmere sweater", "Tailored trousers"], "popularity_score": 94},
            {"trend_name": "Dopamine Dressing", "description": "Bold, saturated colors that lift mood and assert personality.", "key_pieces": ["Neon blazer",      "Color-block dress"], "popularity_score": 88},
            {"trend_name": "Gorpcore Revival",  "description": "Technical outdoor wear fused with high-fashion streetwear.",   "key_pieces": ["Utility vest",     "Trail sneakers"],   "popularity_score": 82},
        ],
        "must_have_colors": ["Terracotta", "Cobalt Blue", "Sage Green", "Warm Beige"],
        "key_silhouettes":  ["Oversized & Relaxed", "Structured Shoulders", "Fluid & Draped"],
        "trending_brands":  ["Toteme", "Jacquemus", "New Balance", "Salomon"],
        "season_overview":  "This season celebrates individuality through sustainable choices and bold personal expression."
    }
