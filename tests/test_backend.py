"""Offline tests with mocked HTTP responses (never call a live service)."""
import json
import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from ocrtoolbox.backends import BackendConfig, classify_error, is_business_error, ocr_image, query_balance
from ocrtoolbox.mcp_server import health_check_tool, ocr_balance, ocr_image_tool


def test_json_files():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name in ["server.json", "mcp-config.example.json"]:
        with open(os.path.join(root, name), encoding="utf-8") as f:
            json.load(f)


def test_business_error_detection():
    assert is_business_error({"result": "你当前余额已不足，请先充值"}) is not None
    assert is_business_error({"result": "没有这个token"}) is not None
    assert is_business_error(["OCR 测试 2026", 0.93]) is None
    assert classify_error("你当前余额已不足") == "INSUFFICIENT_BALANCE"


def test_ocr_image_success_and_error():
    cfg = BackendConfig(name="zndjs", base_url="https://example.invalid", token="")
    with patch("httpx.Client") as mc:
        resp = MagicMock()
        resp.json.return_value = ["Hello", 0.99]
        mc.return_value.__enter__.return_value.post.return_value = resp
        r = ocr_image(cfg, image_base64="aGVsbG8=", method=1)
        assert r.ok and r.text == "Hello" and r.cost_units == 1

        resp.json.return_value = {"result": "你当前余额已不足，请移步 ..."}
        r2 = ocr_image(cfg, image_base64="aGVsbG8=", method=2)
        assert not r2.ok and r2.error_code == "INSUFFICIENT_BALANCE"


def test_mcp_tools():
    cfg = BackendConfig(name="zndjs", base_url="https://example.invalid", balance_path="/chaxun1", health_path="/healthz")
    with patch("ocrtoolbox.mcp_server.get_cfg", return_value=cfg), patch("httpx.Client") as mc:
        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {"ok": True}
        mc.return_value.__enter__.return_value.get.return_value = resp
        h = json.loads(health_check_tool())
        assert h["ok"] is True
        mc.return_value.__enter__.return_value.post.return_value.json.return_value = {"balance": 123}
        b = json.loads(ocr_balance())
        assert b["ok"] is True and b["data"]["balance"] == 123
        mc.return_value.__enter__.return_value.post.return_value.json.return_value = ["Test", 0.9]
        o = json.loads(ocr_image_tool(image_base64="aGVsbG8=", method=1))
        assert o["ok"] is True and o["text"] == "Test"
