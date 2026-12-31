import { NextResponse } from "next/server";

// Canvas evaluation is a read-only POST. Forward a complete body rather than
// streaming it through the generic rewrite, whose socket can be cancelled by
// React Flow's dev-mode mount/unmount cycle.
export const runtime = "nodejs";

const backend = (process.env.OBS_API_BASE_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

export async function POST(request: Request) {
  if (!request.headers.get("content-type")?.includes("application/json")) {
    return NextResponse.json({ code: "invalid_request", message: "Invia un corpo JSON." }, { status: 415 });
  }
  try {
    const body = await request.text();
    const response = await fetch(`${backend}/api/v1/investigation/evaluate`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Connection: "close" },
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(180_000),
    });
    return new Response(await response.arrayBuffer(), {
      status: response.status,
      headers: { "Content-Type": response.headers.get("content-type") ?? "application/json" },
    });
  } catch (error) {
    const timeout = error instanceof Error && error.name === "TimeoutError";
    console.warn("Canvas evaluation: backend transport failed", error);
    return NextResponse.json({
      code: "canvas_transport",
      message: timeout ? "Il calcolo del nodo ha superato il tempo disponibile. Riprova." :
        "Connessione al motore investigativo interrotta. Riprova.",
    }, { status: timeout ? 504 : 502 });
  }
}
