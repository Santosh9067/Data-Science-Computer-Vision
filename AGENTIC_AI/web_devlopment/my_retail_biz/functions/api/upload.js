function json(value, status = 200) {
  return new Response(JSON.stringify(value), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" }
  });
}

export async function onRequestPost(context) {
  if (!context.env.ADMIN_PASSWORD || context.request.headers.get("x-admin-password") !== context.env.ADMIN_PASSWORD) {
    return json({ error: "Unauthorized" }, 401);
  }
  let body;
  try { body = await context.request.json(); } catch { return json({ error: "Invalid JSON" }, 400); }
  const match = /^data:(image\/[^;]+);base64,(.+)$/.exec(body.data || "");
  if (!match) return json({ error: "Invalid image data" }, 400);

  const subtype = match[1].split("/")[1].replace("jpeg", "jpg");
  if (!["png", "jpg", "webp"].includes(subtype)) return json({ error: "Unsupported image type" }, 400);

  let bytes;
  try { bytes = Uint8Array.from(atob(match[2]), character => character.charCodeAt(0)); } catch { return json({ error: "Invalid image data" }, 400); }
  if (bytes.byteLength > 5 * 1024 * 1024) return json({ error: "Image exceeds 5 MB" }, 400);

  const key = `${Date.now()}-${crypto.randomUUID()}.${subtype}`;
  await context.env.DB.prepare(
    "INSERT INTO uploaded_images (id,contentType,dataUrl) VALUES (?,?,?)"
  ).bind(key, match[1], body.data).run();
  return json({ url: `/api/images/${key}` }, 201);
}
