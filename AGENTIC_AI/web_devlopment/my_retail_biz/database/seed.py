import json
from pathlib import Path

root = Path(__file__).resolve().parent
products = json.loads((root / "products.json").read_text(encoding="utf-8"))
print(f"Seed catalog ready: {len(products)} products")
