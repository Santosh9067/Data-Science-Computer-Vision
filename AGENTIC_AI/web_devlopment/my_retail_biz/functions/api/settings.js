export async function onRequestGet(context) {
  const result = await context.env.DB.prepare("SELECT key,value FROM settings").all();
  const settings = {};
  for (const row of result.results || []) settings[row.key] = row.value;
  return new Response(JSON.stringify(settings), {
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" }
  });
}
