function json(value, status = 200) {
  return new Response(JSON.stringify(value), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" }
  });
}

function authorized(request, env) {
  return Boolean(env.ADMIN_PASSWORD) && request.headers.get("x-admin-password") === env.ADMIN_PASSWORD;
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

export async function onRequestPut(context) {
  if (!authorized(context.request, context.env)) return json({ error: "Unauthorized" }, 401);
  const id = context.params.id;
  let body;
  try { body = await context.request.json(); } catch { return json({ error: "Invalid JSON" }, 400); }
  const current = await context.env.DB.prepare("SELECT * FROM products WHERE id = ?").bind(id).first();
  if (!current) return json({ error: "Product not found" }, 404);

  const updated = {
    name: String(body.name ?? current.name).trim(),
    price: body.price === undefined ? Number(current.price) : Number(body.price),
    category: body.category ?? current.category,
    description: body.description ?? current.description,
    availability: body.availability ?? current.availability,
    latest: body.latest === undefined ? Number(current.latest) : (body.latest ? 1 : 0),
    images: JSON.stringify(Array.isArray(body.images) ? body.images : JSON.parse(current.images || "[]"))
  };

  await context.env.DB.prepare(
    "UPDATE products SET name=?,price=?,category=?,description=?,availability=?,latest=?,images=? WHERE id=?"
  ).bind(updated.name, updated.price, updated.category, updated.description, updated.availability, updated.latest, updated.images, id).run();

  return json(rowToProduct({ ...current, ...updated }));
}

export async function onRequestDelete(context) {
  if (!authorized(context.request, context.env)) return json({ error: "Unauthorized" }, 401);
  const id = context.params.id;
  const result = await context.env.DB.prepare("DELETE FROM products WHERE id = ?").bind(id).run();
  if (!result.meta.changes) return json({ error: "Product not found" }, 404);
  return json({ ok: true });
}
