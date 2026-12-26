"""Backend adapters for ocrtoolbox."""
from __future__ import annotations

import base64
import os
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

import httpx


@dataclass
class BackendConfig:
    name: str
    base_url: str
    ocr_path: str = "/ocr"
    balance_path: str = "/chaxun1"
    health_path: str = "/healthz"
    token: str = ""
    timeout: float = 60.0


@dataclass
class OcrResult:
    ok: bool
    text: str = ""
    raw: Any = None
    backend: str = ""
    endpoint: str = ""
    method: int = 1
    cost_units: int = 1
    free_quota_hint: str = ""
    error_code: str = ""
    message: str = ""


def load_backend(name: Optional[str] = None) -> BackendConfig:
    name = (name or os.environ.get("OCR_BACKEND") or "zndjs").strip().lower()
    if name == "zndjs":
        return BackendConfig(
            name="zndjs",
            base_url=os.environ.get("ZNDJS_OCR_BASE_URL", "https://www.zndjs.cn:8888").rstrip("/"),
            token=os.environ.get("ZNDJS_OCR_TOKEN", "").strip(),
            timeout=float(os.environ.get("ZNDJS_OCR_TIMEOUT", "60")),
        )
    if name == "http_generic":
        return BackendConfig(
            name="http_generic",
            base_url=os.environ.get("GENERIC_OCR_URL", "").rstrip("/"),
            ocr_path="",
            balance_path=os.environ.get("GENERIC_OCR_BALANCE_URL", ""),
            health_path="",
            token=os.environ.get("GENERIC_OCR_TOKEN", "").strip(),
            timeout=float(os.environ.get("GENERIC_OCR_TIMEOUT", "60")),
        )
    raise ValueError(f"Unsupported OCR_BACKEND: {name}")


def encode_image(path: Optional[str] = None, data: Optional[str] = None) -> str:
    if data:
        return data.split(",", 1)[-1] if data.startswith("data:") else data
    if not path:
        raise ValueError("image_path or image_base64 is required")
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def is_business_error(payload: Any) -> Optional[str]:
    """HTTP 200 can still carry a Chinese error message in result."""
    if isinstance(payload, dict) and isinstance(payload.get("result"), str):
        msg = payload["result"]
        low = msg.lower()
        if any(k in low for k in ("余额", "不足", "token", "失败", "错误", "参数", "没有这个")):
            return msg
    if isinstance(payload, str):
        low = payload.lower()
        if any(k in low for k in ("余额", "不足", "token", "失败", "错误", "参数")):
            return payload
    return None


def classify_error(msg: str) -> str:
    if "余额" in msg or "不足" in msg or "超期" in msg or "次数不够" in msg:
        return "INSUFFICIENT_BALANCE"
    if "token" in msg.lower() or "没有这个" in msg:
        return "TOKEN_INVALID"
    if "图像" in msg or "图片" in msg or "image" in msg.lower():
        return "INVALID_IMAGE"
    return "RECOGNITION_FAILED"


def _payload_to_text(payload: Any, method: int) -> str:
    if isinstance(payload, list):
        if method == 1 and payload and isinstance(payload[0], (str, int, float)):
            return str(payload[0])
        texts = []
        for item in payload:
            if isinstance(item, list) and len(item) >= 2 and isinstance(item[1], list):
                texts.append(str(item[1][0]))
            elif isinstance(item, (str, int, float)):
                texts.append(str(item))
        return "\n".join(texts)
    if isinstance(payload, str):
        return payload
    if isinstance(payload, dict):
        if isinstance(payload.get("result"), str):
            return payload["result"]
        return str(payload)
    return str(payload)


def ocr_image(
    cfg: BackendConfig,
    image_path: Optional[str] = None,
    image_base64: Optional[str] = None,
    method: int = 1,
    quyu: Optional[list] = None,
    thresh: Optional[int] = None,
) -> OcrResult:
    url = cfg.base_url + cfg.ocr_path
    try:
        img = encode_image(image_path, image_base64)
    except Exception as e:
        return OcrResult(ok=False, backend=cfg.name, endpoint=url, method=method,
                         error_code="INVALID_IMAGE", message=str(e))

    body: Dict[str, Any] = {"token": cfg.token, "method": method, "image": img}
    if quyu:
        body["quyu"] = quyu
    if thresh is not None:
        body["thresh"] = thresh
    try:
        with httpx.Client(timeout=cfg.timeout) as client:
            resp = client.post(url, json=body)
            resp.raise_for_status()
            payload = resp.json()
    except Exception as e:
        return OcrResult(ok=False, backend=cfg.name, endpoint=url, method=method,
                         error_code="BACKEND_UNAVAILABLE", message=str(e))

    err_msg = is_business_error(payload)
    if err_msg:
        return OcrResult(ok=False, backend=cfg.name, endpoint=url, method=method,
                         error_code=classify_error(err_msg), message=err_msg, raw=payload)
    return OcrResult(
        ok=True,
        text=_payload_to_text(payload, method),
        raw=payload,
        backend=cfg.name,
        endpoint=url,
        method=method,
        cost_units=method,
        free_quota_hint="10 credits per IP per day on the default backend; billed by method (1 or 2).",
    )


def query_balance(cfg: BackendConfig) -> Dict[str, Any]:
    if not cfg.balance_path:
        return {"ok": False, "error_code": "NOT_SUPPORTED", "message": "Backend has no balance endpoint"}
    url = cfg.base_url + cfg.balance_path
    try:
        with httpx.Client(timeout=cfg.timeout) as client:
            resp = client.post(url, json={"token": cfg.token})
            resp.raise_for_status()
            payload = resp.json()
    except Exception as e:
        return {"ok": False, "error_code": "BACKEND_UNAVAILABLE", "message": str(e)}
    if isinstance(payload, dict) and isinstance(payload.get("result"), str):
        if "没有这个token" in payload["result"] or "失败" in payload["result"]:
            return {"ok": False, "error_code": "TOKEN_INVALID", "message": payload["result"]}
    return {"ok": True, "backend": cfg.name, "data": payload}


def health_check(cfg: BackendConfig) -> Dict[str, Any]:
    if not cfg.health_path:
        return {"ok": True, "backend": cfg.name, "note": "No health endpoint configured"}
    url = cfg.base_url + cfg.health_path
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url)
            return {"ok": resp.status_code < 400, "backend": cfg.name, "status_code": resp.status_code}
    except Exception as e:
        return {"ok": False, "backend": cfg.name, "message": str(e)}
