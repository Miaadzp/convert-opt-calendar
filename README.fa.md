# واسط تحلیل تصویر Dropbox با هوش مصنوعی

یک سرویس مستقل مبتنی بر FastAPI که لینک اشتراک‌گذاری Dropbox را می‌گیرد، تصویر را در حافظه دریافت می‌کند و برای تحلیل بصری به OpenAI Responses API می‌فرستد.

## پیش‌نیازها

- Python 3.12 یا Docker
- کلید API از OpenAI
- لینک اشتراک‌گذاری تصویر در Dropbox

## اجرای محلی

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
```

متغیرهای محیطی را تنظیم کن:

Windows PowerShell:
```powershell
$env:OPENAI_API_KEY="کلید API"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Linux/macOS:
```bash
export OPENAI_API_KEY="کلید API"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

سپس مرورگر را در نشانی `http://127.0.0.1:8000` باز کن.

## اجرا با Docker

```bash
docker build -t dropbox-vision-bridge .
docker run --rm -p 8000:8000 -e OPENAI_API_KEY="کلید API" dropbox-vision-bridge
```

## API

- `GET /`: رابط وب فارسی
- `GET /health`: وضعیت سرویس و وجود کلید API
- `POST /analyze`: فرم شامل `dropbox_url` و `prompt`؛ پاسخ JSON شامل متن تحلیل

## تنظیمات

| متغیر | مقدار پیش‌فرض | کاربرد |
|---|---:|---|
| OPENAI_API_KEY | خالی | کلید API |
| OPENAI_MODEL | gpt-4.1 | مدل تحلیل تصویر |
| MAX_IMAGE_BYTES | 12582912 | حداکثر حجم تصویر (۱۲ MiB) |
| REQUEST_TIMEOUT | 45 | مهلت درخواست برحسب ثانیه |

## امنیت و محدودیت‌ها

- فقط HTTPS و دامنه‌های Dropbox پذیرفته می‌شوند؛ مقصد هر تغییرمسیر نیز بررسی می‌شود.
- فقط JPEG، PNG، WebP و GIF پذیرفته می‌شوند.
- تصویر روی دیسک ذخیره نمی‌شود و در حافظه پردازش می‌شود.
- کلید API را در Git یا فایل‌های عمومی قرار نده؛ آن را به‌صورت Environment Variable یا Secret در میزبان تنظیم کن.
- لینک‌های خصوصی، محدودشده یا نیازمند ورود به Dropbox ممکن است قابل دریافت نباشند.
- این سرویس مستقل از ChatGPT است. برای استفاده از آن در چت‌های ChatGPT باید روی میزبان عمومی امن مستقر و از طریق MCP/Connector سازگار متصل شود. ساخت مخزن به‌تنهایی چنین اتصالی ایجاد نمی‌کند.
- برای انتشار عمومی، احراز هویت، محدودسازی نرخ درخواست و سیاست لاگ‌گیری متناسب با محیط استقرار اضافه شود.
