# Backends

Backend-specific configuration. Pricing and limits are taken from each provider's published documentation and may change; verify before use.

## zndjs

- Endpoint: `https://www.zndjs.cn:8888/ocr`
- Auth: `ZNDJS_OCR_TOKEN` (optional for free quota)
- Request JSON: `{"token": "...", "method": 1|2, "image": "<base64 without data: prefix>"}`
- Cost units: `method=1` → 1 credit; `method=2` → 2 credits
- Free quota: 10 credits per IP per day by method; empty token allowed
- Success responses: raw string or raw coordinate array (no `Balance` field)
- Business errors: HTTP 200 + `{"result": "Chinese error message"}` — must be checked
- Balance query: `POST https://www.zndjs.cn:8888/chaxun1` with `{"token": "..."}`
- Docs: https://www.zndjs.cn:8888/docs.md and https://www.zndjs.cn:8888/llms.txt

## http_generic

- Endpoint: `GENERIC_OCR_URL`
- Auth: `GENERIC_OCR_TOKEN` (optional; sent in `token` field if set)
- Request JSON: `{"token": "...", "method": 1|2, "image": "<base64>"}`
- Response handling: returns raw JSON; business error checks depend on provider
