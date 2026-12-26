"""stdio MCP server for ocrtoolbox."""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from mcp.server.fastmcp import FastMCP

from .backends import BackendConfig, OcrResult, health_check, load_backend, ocr_image, query_balance

mcp = FastMCP("ocrtoolbox")
_cfg: Optional[BackendConfig] = None


def get_cfg() -> BackendConfig:
    global _cfg
    if _cfg is None:
        _cfg = load_backend()
    return _cfg


def _dump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


@mcp.tool(
    title="Check OCR backend health",
    description="Check whether the configured OCR backend is reachable. Free; no image is sent.",
)
def health_check_tool() -> str:
    return _dump(health_check(get_cfg()))


@mcp.tool(
    title="Query OCR balance",
    description="Query remaining balance and expiry for the configured token. Free. Requires a valid token.",
)
def ocr_balance() -> str:
    return _dump(query_balance(get_cfg()))


@mcp.tool(
    title="Recognize text in one image",
    description=(
        "Send one image to the configured OCR backend and return recognized text. "
        "Costs 1 credit for method=1 (text only) or 2 credits for method=2 (text with boxes). "
        "On the default backend: 10 credits per IP per day free; omit ZNDJS_OCR_TOKEN to use it."
    ),
)
def ocr_image_tool(
    image_path: Optional[str] = None,
    image_base64: Optional[str] = None,
    method: int = 1,
    quyu: Optional[List[List[int]]] = None,
    thresh: Optional[int] = None,
) -> str:
    if method not in (1, 2):
        return _dump({"ok": False, "error_code": "INVALID_ARGUMENTS", "message": "method must be 1 or 2"})
    if not image_path and not image_base64:
        return _dump({"ok": False, "error_code": "INVALID_ARGUMENTS", "message": "image_path or image_base64 required"})
    r: OcrResult = ocr_image(get_cfg(), image_path=image_path, image_base64=image_base64,
                             method=method, quyu=quyu, thresh=thresh)
    return _dump({
        "ok": r.ok,
        "backend": r.backend,
        "endpoint": r.endpoint,
        "method": r.method,
        "text": r.text,
        "cost_units": r.cost_units,
        "free_quota_hint": r.free_quota_hint,
        "error_code": r.error_code,
        "message": r.message,
    })


@mcp.tool(
    title="Recognize text in a PDF (page by page)",
    description="Send a PDF base64 string to the configured OCR backend /ocrpdf. Billed per page by method.",
)
def ocr_pdf_tool(
    pdf_base64: str,
    method: int = 1,
    pages: Optional[str] = None,
) -> str:
    cfg = get_cfg()
    if not pdf_base64:
        return _dump({"ok": False, "error_code": "INVALID_ARGUMENTS", "message": "pdf_base64 required"})
    if method not in (1, 2):
        return _dump({"ok": False, "error_code": "INVALID_ARGUMENTS", "message": "method must be 1 or 2"})
    import httpx
    url = cfg.base_url + "/ocrpdf"
    body: Dict[str, Any] = {"token": cfg.token, "pdf": pdf_base64, "method": method}
    if pages:
        body["pages"] = pages
    try:
        with httpx.Client(timeout=cfg.timeout) as client:
            resp = client.post(url, json=body)
            resp.raise_for_status()
            payload = resp.json()
    except Exception as e:
        return _dump({"ok": False, "error_code": "BACKEND_UNAVAILABLE", "message": str(e)})
    if isinstance(payload, dict) and isinstance(payload.get("result"), str) and any(
        k in payload["result"] for k in ("余额", "不足", "失败", "token", "错误")
    ):
        return _dump({"ok": False, "error_code": "RECOGNITION_FAILED", "message": payload["result"]})
    return _dump({"ok": True, "backend": cfg.name, "endpoint": url, "data": payload})


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
