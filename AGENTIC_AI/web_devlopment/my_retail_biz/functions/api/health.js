export async function onRequestGet(context) {
  return new Response(JSON.stringify({
    ok: true,
    database: Boolean(context.env.DB),
    uploads: Boolean(context.env.DB)
  }), { headers: { "Content-Type": "application/json" } });
}
