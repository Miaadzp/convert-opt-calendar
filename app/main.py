from __future__ import annotations

import base64
import os
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse, urljoin

import httpx
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse

APP_NAME = "Dropbox Vision Bridge"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1").strip()
MAX_IMAGE_BYTES = int(os.getenv("MAX_IMAGE_BYTES", str(12 * 1024 * 1024)))
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "45"))
ALLOWED_HOSTS = {"dropbox.com", "www.dropbox.com", "dl.dropboxusercontent.com", "dropboxusercontent.com"}
IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}

app = FastAPI(title=APP_NAME, version="1.0.0")

PAGE = """<!doctype html>
<html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>تحلیل تصویر Dropbox</title><style>
body{font-family:Tahoma,Arial,sans-serif;background:#f3f5f9;color:#172033;margin:0;padding:24px}
main{max-width:760px;margin:6vh auto;background:white;padding:28px;border-radius:16px;box-shadow:0 8px 32px #14213d12}
h1{font-size:23px;margin-top:0}p{line-height:1.9;color:#526078}input,textarea,button{box-sizing:border-box;width:100%;padding:13px;border:1px solid #cbd3df;border-radius:9px;font:inherit;margin:8px 0 14px}
textarea{min-height:110px}button{background:#172554;color:white;border:0;cursor:pointer}button:disabled{opacity:.6}
#result{white-space:pre-wrap;line-height:1.9;background:#f5f7fb;padding:16px;border-radius:9px;min-height:40px}
small{color:#69758a}
</style></head><body><main><h1>تحلیل تصویر Dropbox</h1>
<p>لینک اشتراک‌گذاری تصویر Dropbox را وارد کن. تصویر در حافظه پردازش می‌شود و روی سرور ذخیره نمی‌شود.</p>
<form id="f"><label>لینک تصویر</label><input name="dropbox_url" type="url" required placeholder="https://www.dropbox.com/s/...">
<label>درخواست از مدل</label><textarea name="prompt">محتوای تصویر را دقیق توصیف کن. اگر ساعت یا عددی در تصویر دیده می‌شود، آن را با ذکر میزان اطمینان بخوان.</textarea>
<button id="b">تحلیل تصویر</button></form><div id="result">نتیجه اینجا نمایش داده می‌شود.</div><small>نیازمند تنظیم OPENAI_API_KEY روی سرور است.</small></main>
<script>const f=document.querySelector('#f'),b=document.querySelector('#b'),r=document.querySelector('#result');f.addEventListener('submit',async e=>{e.preventDefault();b.disabled=true;r.textContent='در حال دریافت و تحلیل تصویر…';try{const x=await fetch('/analyze',{method:'POST',body:new FormData(f)});const j=await x.json();if(!x.ok)throw new Error(j.detail||'خطا');r.textContent=j.answer;}catch(err){r.textContent='خطا: '+err.message;}finally{b.disabled=false;}});</script>
</body></html>"""


def normalize_dropbox_url(value: str) -> str:
    parsed = urlparse(value.strip())
    if parsed.scheme != "https" or (parsed.hostname or "").lower() not in ALLOWED_HOSTS:
        raise HTTPException(400, "فقط لینک HTTPS اشتراک‌گذاری Dropbox پذیرفته می‌شود.")
    if not parsed.path or parsed.path == "/":
        raise HTTPException(400, "لینک Dropbox معتبر نیست.")
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query.pop("raw", None)
    query["dl"] = "1"
    return urlunparse(("https", parsed.netloc, parsed.path, "", urlencode(query), ""))


async def download_image(shared_url: str) -> tuple[bytes, str]:
    url = normalize_dropbox_url(shared_url)
    headers = {"User-Agent": "DropboxVisionBridge/1.0", "Accept": "image/*"}
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT, follow_redirects=False) as client:
        for _ in range(6):
            response = await client.get(url, headers=headers)
            if response.is_redirect:
                location = response.headers.get("location")
                if not location:
                    raise HTTPException(502, "تغییرمسیر Dropbox ناقص است.")
                url = urljoin(url, location)
                parsed = urlparse(url)
                if parsed.scheme != "https" or (parsed.hostname or "").lower() not in ALLOWED_HOSTS:
                    raise HTTPException(400, "مقصد تغییرمسیر خارج از دامنه‌های مجاز Dropbox است.")
                continue
            response.raise_for_status()
            content_type = response.headers.get("content-type", "").split(";", 1)[0].lower()
            if content_type not in IMAGE_TYPES:
                raise HTTPException(415, "فایل دریافت‌شده تصویر پشتیبانی‌شده نیست.")
            if len(response.content) > MAX_IMAGE_BYTES:
                raise HTTPException(413, "حجم تصویر بیش از حد مجاز است.")
            if not response.content:
                raise HTTPException(400, "فایل تصویر خالی است.")
            return response.content, content_type
    raise HTTPException(502, "تعداد تغییرمسیرهای Dropbox بیش از حد مجاز است.")


async def ask_openai(image_bytes: bytes, mime_type: str, prompt: str) -> str:
    if not OPENAI_API_KEY:
        raise HTTPException(503, "کلید OPENAI_API_KEY روی سرور تنظیم نشده است.")
    encoded = base64.b64encode(image_bytes).decode("ascii")
    data_url = f"data:{mime_type};base64,{encoded}"
    payload = {
        "model": OPENAI_MODEL,
        "input": [{"role": "user", "content": [
            {"type": "input_text", "text": prompt[:8000]},
            {"type": "input_image", "image_url": data_url},
        ]}],
    }
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        response = await client.post(
            "https://api.openai.com/v1/responses",
            headers={"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"},
            json=payload,
        )
    if response.is_error:
        detail = "خطا از سرویس OpenAI دریافت شد."
        try:
            detail = response.json().get("error", {}).get("message", detail)
        except Exception:
            pass
        raise HTTPException(response.status_code, detail)
    data = response.json()
    chunks: list[str] = []
    for item in data.get("output", []):
        for part in item.get("content", []):
            if part.get("type") == "output_text" and part.get("text"):
                chunks.append(part["text"])
    if not chunks:
        raise HTTPException(502, "پاسخ متنی قابل‌استفاده از مدل دریافت نشد.")
    return "\n".join(chunks)


@app.get("/", response_class=HTMLResponse)
async def home() -> str:
    return PAGE


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "openai_configured": str(bool(OPENAI_API_KEY)).lower()}


@app.post("/analyze")
async def analyze(dropbox_url: str = Form(...), prompt: str = Form("لطفاً تصویر را توصیف کن.")) -> JSONResponse:
    if len(dropbox_url) > 2048:
        raise HTTPException(400, "لینک بیش از حد طولانی است.")
    image_bytes, mime_type = await download_image(dropbox_url)
    answer = await ask_openai(image_bytes, mime_type, prompt)
    return JSONResponse({"answer": answer, "model": OPENAI_MODEL, "image_bytes": len(image_bytes)})
