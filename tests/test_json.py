import json
import os

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for name in ["server.json", "mcp-config.example.json"]:
    with open(os.path.join(root, name), encoding="utf-8") as f:
        json.load(f)
print("JSON OK")
