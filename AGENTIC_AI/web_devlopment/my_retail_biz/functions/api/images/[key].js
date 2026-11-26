export async function onRequestGet(context) {
  const key = context.params.key;
  const object = await context.env.DB.prepare(
    "SELECT contentType,dataUrl FROM uploaded_images WHERE id=?"
  ).bind(key).first();
  if (!object) return new Response("Not found", { status: 404 });

  const match = /^data:[^;]+;base64,(.+)$/.exec(object.dataUrl);
  if (!match) return new Response("Invalid image", { status: 500 });
  const bytes = Uint8Array.from(atob(match[1]), character => character.charCodeAt(0));
  return new Response(bytes, {
    headers: {
      "Content-Type": object.contentType || "application/octet-stream",
      "Cache-Control": "public, max-age=86400"
    }
  });
}
