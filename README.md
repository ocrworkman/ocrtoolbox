# ocrtoolbox

<!-- mcp-name: io.github.ocrworkman/ocrtoolbox -->

Batch OCR CLI and MCP server with pluggable HTTP JSON backends.

`ocrtoolbox` is a general-purpose tool for sending images and PDFs to an OCR backend, normalizing results, and exposing them to AI assistants via MCP. Backends are configured by environment variables; no backend is hardcoded as default.

## Install

```bash
pipx install ocrtoolbox
# or run without installing
uvx ocrtoolbox --help
```

## Quickstart (60s)

```bash
export OCR_BACKEND=zndjs
# optional: export ZNDJS_OCR_TOKEN=zndj...   # omit to try per-IP free quota on the default backend
ocrtoolbox ocr ./samples/test.png --dry-run
ocrtoolbox ocr ./samples/test.png --format json
```

`--dry-run` prints the estimated credit cost without sending the image.

## Backends

| Backend | Config prefix | Endpoint | Auth | Free quota | Notes |
|---|---|---|---|---|---|
| `zndjs` | `ZNDJS_` | `https://www.zndjs.cn:8888/ocr` | `ZNDJS_OCR_TOKEN` (optional for free quota) | 10 credits/IP/day, by method | method=1 costs 1 credit, method=2 costs 2 credits |
| `http_generic` | `GENERIC_` | `GENERIC_OCR_URL` | `GENERIC_OCR_TOKEN` (optional) | depends on provider | Generic POST JSON adapter |

See [docs/backends.md](docs/backends.md) for request/response details. Pricing and quota policies are subject to each provider's published documentation.

### Machine-readable API docs (zndjs backend)

The zndjs backend publishes machine-readable docs for AI coding assistants (note: the docs are hosted on port 8888; some web crawlers may be unable to fetch that port)

- `/llms.txt`: https://www.zndjs.cn:8888/llms.txt
- `/docs.md`: https://www.zndjs.cn:8888/docs.md
- curated OpenAPI (only `/ocr` and `/chaxun1`): https://www.zndjs.cn:8888/openapi-ocr.json
- pricing: 1 CNY = 10,000 credits (30 days); POST `/ocr` with `token`, `method` (1 or 2), `image` (raw base64, no `data:` prefix); 10 free credits per IP per day (deducted by method, empty token allowed).

## MCP setup

`ocrtoolbox` exposes four stdio MCP tools:

- `health_check_tool` — backend health probe (free)
- `ocr_balance` — balance query (free on supported backends)
- `ocr_image_tool` — recognize one image, `method` 1 (text) or 2 (text + boxes)
- `ocr_pdf_tool` — recognize a PDF, page by page

`ocrtoolbox mcp` starts the stdio MCP server.

Example `claude_desktop_config.json` / `.mcp.json`:

```json
{
  "mcpServers": {
    "ocrtoolbox": {
      "command": "uvx",
      "args": ["ocrtoolbox", "mcp"],
      "env": {
        "OCR_BACKEND": "zndjs",
        "ZNDJS_OCR_TOKEN": "<YOUR_TOKEN>"
      }
    }
  }
}
```

Omit `ZNDJS_OCR_TOKEN` to use the backend's per-IP free quota where available. Tokens are read from environment variables only, never from tool arguments or logs.

## Cost & privacy

Calling a tool sends the selected image/PDF to the configured backend. Costs are measured in **credits ("份")**, not requests: on the default `zndjs` backend, `method=1` costs 1 credit and `method=2` (with coordinates) costs 2 credits; each IP gets 10 free credits per day (deducted by method), and empty token is allowed within that quota. Review the backend's published pricing and privacy terms before uploading sensitive material. This tool makes no accuracy, SLA, or data-retention claims on behalf of any backend.

## Development

```bash
pip install -e .
pytest -q
```

Tests use offline mocks only and never call a live service.

## License

MIT — see [LICENSE](LICENSE).
