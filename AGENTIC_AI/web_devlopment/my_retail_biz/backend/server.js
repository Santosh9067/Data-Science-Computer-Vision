const http = require("http");
const fs = require("fs");
const path = require("path");

const root = path.resolve(__dirname, "..");
const productsFile = path.join(root, "database", "products.json");
const settingsFile = path.join(root, "database", "settings.json");
const imageDir = path.join(root, "product-images");

if (!fs.existsSync(imageDir)) fs.mkdirSync(imageDir, { recursive: true });

function readJson(file) {
  return JSON.parse(fs.readFileSync(file, "utf8"));
}

function writeJson(file, value) {
  fs.writeFileSync(file, JSON.stringify(value, null, 2));
}

function send(res, status, value, type = "application/json") {
  res.writeHead(status, { "Content-Type": type, "Cache-Control": "no-store" });
  res.end(typeof value === "string" ? value : JSON.stringify(value));
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let body = "";
    req.on("data", chunk => {
      body += chunk;
      if (body.length > 8_000_000) {
        req.destroy();
        reject(new Error("Request too large"));
      }
    });
    req.on("end", () => {
      try { resolve(body ? JSON.parse(body) : {}); }
      catch { reject(new Error("Invalid JSON")); }
    });
  });
}

function slug(value) {
  return String(value).toLowerCase().trim().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || `product-${Date.now()}`;
}

const mimeTypes = {
  ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8", ".json": "application/json",
  ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg", ".webp": "image/webp", ".ico": "image/x-icon"
};

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host || "localhost"}`);
  const pathname = decodeURIComponent(url.pathname);

  if (pathname === "/api/products" && req.method === "GET") {
    return send(res, 200, readJson(productsFile).sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt)));
  }

  if (pathname === "/api/settings" && req.method === "GET") {
    return send(res, 200, readJson(settingsFile));
  }

  if (pathname === "/api/products" && req.method === "POST") {
    try {
      const body = await readBody(req);
      const products = readJson(productsFile);
      const id = slug(body.name);
      if (products.some(product => product.id === id)) return send(res, 409, { error: "A product with this name already exists" });

      const product = {
        id,
        name: String(body.name || "").trim(),
        price: Number(body.price) || 0,
        category: String(body.category || "Essence / Fragrances"),
        description: String(body.description || ""),
        availability: body.availability === "Out of stock" ? "Out of stock" : "Available",
        latest: Boolean(body.latest),
        createdAt: new Date().toISOString(),
        images: Array.isArray(body.images) ? body.images : []
      };
      products.push(product);
      writeJson(productsFile, products);
      return send(res, 201, product);
    } catch (error) { return send(res, 400, { error: error.message }); }
  }

  if (pathname.startsWith("/api/products/") && ["PUT", "DELETE"].includes(req.method)) {
    const id = pathname.split("/").pop();
    const products = readJson(productsFile);
    const index = products.findIndex(product => product.id === id);
    if (index === -1) return send(res, 404, { error: "Product not found" });

    if (req.method === "DELETE") {
      products.splice(index, 1);
      writeJson(productsFile, products);
      return send(res, 200, { ok: true });
    }

    try {
      const body = await readBody(req);
      products[index] = {
        ...products[index],
        name: String(body.name || products[index].name).trim(),
        price: body.price === undefined ? products[index].price : Number(body.price),
        category: body.category || products[index].category,
        description: body.description ?? products[index].description,
        availability: body.availability || products[index].availability,
        latest: body.latest === undefined ? products[index].latest : Boolean(body.latest),
        images: Array.isArray(body.images) ? body.images : products[index].images
      };
      writeJson(productsFile, products);
      return send(res, 200, products[index]);
    } catch (error) { return send(res, 400, { error: error.message }); }
  }

  if (pathname === "/api/upload" && req.method === "POST") {
    try {
      const body = await readBody(req);
      const matches = /^data:(image\/[^;]+);base64,(.+)$/.exec(body.data || "");
      if (!matches) return send(res, 400, { error: "Invalid image data" });
      const ext = matches[1].split("/")[1].replace("jpeg", "jpg");
      const filename = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}.${ext}`;
      fs.writeFileSync(path.join(imageDir, filename), Buffer.from(matches[2], "base64"));
      return send(res, 201, { url: `/product-images/${filename}` });
    } catch (error) { return send(res, 400, { error: error.message }); }
  }

  let filePath;
  if (pathname === "/" || pathname === "/index.html") filePath = path.join(root, "frontend", "index.html");
  else if (pathname === "/admin" || pathname === "/admin/") filePath = path.join(root, "admin-dashboard", "index.html");
  else if (pathname.startsWith("/product-images/")) filePath = path.join(root, pathname.slice(1));
  else if (pathname.startsWith("/public-assets/")) filePath = path.join(root, pathname.slice(1));
  else filePath = path.join(root, "frontend", pathname.slice(1));

  const resolved = path.resolve(filePath);
  if (!resolved.startsWith(root + path.sep)) return send(res, 403, "Forbidden", "text/plain");
  fs.readFile(resolved, (error, data) => {
    if (error) return send(res, 404, "Not found", "text/plain");
    send(res, 200, data, mimeTypes[path.extname(resolved).toLower()] || "application/octet-stream");
  });
});

const port = Number(process.env.PORT) || 3000;
server.listen(port, () => console.log(`Retail website running at http://localhost:${port}`));
