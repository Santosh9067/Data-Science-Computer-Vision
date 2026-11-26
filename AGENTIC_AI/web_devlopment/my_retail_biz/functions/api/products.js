function json(value, status = 200) {
  return new Response(JSON.stringify(value), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" }
  });
}

function authorized(request, env) {
  return Boolean(env.ADMIN_PASSWORD) && request.headers.get("x-admin-password") === env.ADMIN_PASSWORD;
}

function slug(value) {
  const result = String(value).toLowerCase().trim().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  return result || `product-${Date.now()}`;
}

function rowToProduct(row) {
  let images = [];
  try { images = JSON.parse(row.images || "[]"); } catch { images = []; }
  return {
    id: row.id,
    name: row.name,
    price: Number(row.price),
    category: row.category,
    description: row.description,
    availability: row.availability,
    latest: Boolean(row.latest),
    createdAt: row.createdAt,
    images
  };
}

export async function onRequestGet(context) {
  const result = await context.env.DB.prepare(
    "SELECT * FROM products ORDER BY createdAt DESC"
  ).all();
  return json((result.results || []).map(rowToProduct));
}

export async function onRequestPost(context) {
  if (!authorized(context.request, context.env)) return json({ error: "Unauthorized" }, 401);
  let body;
  try { body = await context.request.json(); } catch { return json({ error: "Invalid JSON" }, 400); }

  const name = String(body.name || "").trim();
  if (!name) return json({ error: "Product name is required" }, 400);
  const id = slug(name);
  const existing = await context.env.DB.prepare("SELECT id FROM products WHERE id = ?").bind(id).first();
  if (existing) return json({ error: "A product with this name already exists" }, 409);

  const product = {
    id,
    name,
    price: Number(body.price) || 0,
    category: String(body.category || "Essence / Fragrances"),
    description: String(body.description || ""),
    availability: body.availability === "Out of stock" ? "Out of stock" : "Available",
    latest: body.latest ? 1 : 0,
    createdAt: new Date().toISOString(),
    images: JSON.stringify(Array.isArray(body.images) ? body.images : [])
  };

  await context.env.DB.prepare(
    "INSERT INTO products (id,name,price,category,description,availability,latest,createdAt,images) VALUES (?,?,?,?,?,?,?,?,?)"
  ).bind(product.id, product.name, product.price, product.category, product.description, product.availability, product.latest, product.createdAt, product.images).run();

  return json(rowToProduct(product), 201);
}
