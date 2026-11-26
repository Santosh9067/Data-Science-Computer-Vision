from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from pathlib import Path
import base64
import json
import mimetypes
import os
import re
import time

ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_FILE = ROOT / "database" / "products.json"
SETTINGS_FILE = ROOT / "database" / "settings.json"
IMAGE_DIR = ROOT / "product-images"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)


def read_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def write_json(path, value):
    with path.open("w", encoding="utf-8") as file:
        json.dump(value, file, indent=2, ensure_ascii=False)


def slug(value):
    result = re.sub(r"[^a-z0-9]+", "-", value.lower().strip()).strip("-")
    return result or f"product-{int(time.time())}"


class RetailHandler(BaseHTTPRequestHandler):
    def send_json(self, status, value):
        data = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def read_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length > 8_000_000:
            raise ValueError("Request too large")
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8")) if raw else {}

    def do_GET(self):
        pathname = urlparse(self.path).path
        if pathname == "/api/products":
            products = read_json(PRODUCTS_FILE)
            products.sort(key=lambda item: item.get("createdAt", ""), reverse=True)
            return self.send_json(200, products)
        if pathname == "/api/settings":
            return self.send_json(200, read_json(SETTINGS_FILE))

        if pathname in ("/", "/index.html"):
            file_path = ROOT / "frontend" / "index.html"
        elif pathname in ("/admin", "/admin/"):
            file_path = ROOT / "admin-dashboard" / "index.html"
        elif pathname.startswith("/product-images/"):
            file_path = ROOT / pathname.lstrip("/")
        elif pathname.startswith("/public-assets/"):
            file_path = ROOT / pathname.lstrip("/")
        elif pathname.startswith("/frontend/"):
            file_path = ROOT / pathname.lstrip("/")
        elif pathname.startswith("/admin-dashboard/"):
            file_path = ROOT / pathname.lstrip("/")
        else:
            file_path = ROOT / "frontend" / pathname.lstrip("/")

        if not file_path.resolve().is_relative_to(ROOT.resolve()) or not file_path.is_file():
            self.send_error(404, "Not found")
            return

        data = file_path.read_bytes()
        content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        pathname = urlparse(self.path).path
        try:
            body = self.read_body()
            if pathname == "/api/upload":
                match = re.match(r"^data:(image/[^;]+);base64,(.+)$", body.get("data", ""), re.DOTALL)
                if not match:
                    return self.send_json(400, {"error": "Invalid image data"})
                subtype = match.group(1).split("/", 1)[1].replace("jpeg", "jpg")
                filename = f"{int(time.time() * 1000)}-{os.urandom(3).hex()}.{subtype}"
                (IMAGE_DIR / filename).write_bytes(base64.b64decode(match.group(2)))
                return self.send_json(201, {"url": f"/product-images/{filename}"})

            if pathname == "/api/products":
                products = read_json(PRODUCTS_FILE)
                product_id = slug(str(body.get("name", "")))
                if any(product["id"] == product_id for product in products):
                    return self.send_json(409, {"error": "A product with this name already exists"})
                product = {
                    "id": product_id,
                    "name": str(body.get("name", "")).strip(),
                    "price": float(body.get("price", 0) or 0),
                    "category": str(body.get("category", "Essence / Fragrances")),
                    "description": str(body.get("description", "")),
                    "availability": "Out of stock" if body.get("availability") == "Out of stock" else "Available",
                    "latest": bool(body.get("latest", False)),
                    "createdAt": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
                    "images": body.get("images", []) if isinstance(body.get("images", []), list) else []
                }
                products.append(product)
                write_json(PRODUCTS_FILE, products)
                return self.send_json(201, product)
        except (json.JSONDecodeError, ValueError) as error:
            return self.send_json(400, {"error": str(error)})
        self.send_error(404, "Not found")

    def do_PUT(self):
        pathname = urlparse(self.path).path
        if not pathname.startswith("/api/products/"):
            return self.send_error(404, "Not found")
        product_id = pathname.rsplit("/", 1)[-1]
        try:
            body = self.read_body()
            products = read_json(PRODUCTS_FILE)
            index = next((i for i, product in enumerate(products) if product["id"] == product_id), None)
            if index is None:
                return self.send_json(404, {"error": "Product not found"})
            current = products[index]
            current.update({
                "name": str(body.get("name", current["name"])).strip(),
                "price": float(body.get("price", current["price"])),
                "category": body.get("category", current["category"]),
                "description": body.get("description", current["description"]),
                "availability": body.get("availability", current["availability"]),
                "latest": bool(body.get("latest", current["latest"])),
                "images": body.get("images", current["images"])
            })
            write_json(PRODUCTS_FILE, products)
            return self.send_json(200, current)
        except (json.JSONDecodeError, ValueError) as error:
            return self.send_json(400, {"error": str(error)})

    def do_DELETE(self):
        pathname = urlparse(self.path).path
        if not pathname.startswith("/api/products/"):
            return self.send_error(404, "Not found")
        product_id = pathname.rsplit("/", 1)[-1]
        products = read_json(PRODUCTS_FILE)
        remaining = [product for product in products if product["id"] != product_id]
        if len(remaining) == len(products):
            return self.send_json(404, {"error": "Product not found"})
        write_json(PRODUCTS_FILE, remaining)
        return self.send_json(200, {"ok": True})

    def log_message(self, format, *args):
        print("%s - %s" % (self.address_string(), format % args))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), RetailHandler)
    print(f"Retail website running at http://localhost:{port}")
    server.serve_forever()
