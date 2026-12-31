import { NextResponse } from "next/server";

// Short, bounded control requests, forwarded independently of the generic
// Next rewrite. The agent's computations remain in the Python worker.
export const runtime = "nodejs";
export const dynamic = "force-dynamic";
const backend = (process.env.OBS_API_BASE_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");
type Context = { params: Promise<{ path: string[] }> };

async function forward(request: Request, context: Context) {
  const { path } = await context.params;
  const subpath = path.join("/");
  const isGet = request.method === "GET";
  const allowed = isGet
    ? /^(status|lookup|runs\/[a-f0-9]{32})$/.test(subpath)
    : /^(runs|runs\/[a-f0-9]{32}\/(stop|approval))$/.test(subpath);
  if (!allowed) return NextResponse.json({ code: "not_found", message: "Percorso agente non trovato." }, { status: 404 });
  try {
    const response = await fetch(`${backend}/api/v1/investigation/agent/${subpath}${new URL(request.url).search}`, {
      method: request.method,
      headers: { "Content-Type": "application/json", Connection: "close" },
      body: isGet ? undefined : await request.text(),
      cache: "no-store",
      signal: AbortSignal.timeout(15_000),
    });
    return new Response(await response.arrayBuffer(), {
      status: response.status,
      headers: { "Content-Type": response.headers.get("content-type") ?? "application/json", "Cache-Control": "no-store" },
    });
  } catch (error) {
    const timeout = error instanceof Error && error.name === "TimeoutError";
    console.warn("Canvas agent control proxy", request.method, subpath, timeout ? "timeout" : "transport");
    return NextResponse.json({
      code: "canvas_agent_transport",
      message: timeout ? "Il backend non ha risposto entro 15 secondi." : "Connessione al backend dell’agente interrotta.",
    }, { status: timeout ? 504 : 502 });
  }
}
export const GET = forward;
export const POST = forward;
