import { type NextRequest, NextResponse } from "next/server";
import { backendUnavailable, getPythonApiUrl, readUpstreamJson } from "@/lib/server/python-api";
import { readJsonBody, ApiRequestError, guardDemoApi } from "@/lib/server/api-security";

const ALLOWED_EVENTS = new Set([
  "planner_view","form_submit","generation_success","generation_error",
  "result_view","card_assist_open","view_route_click",
  "export_pdf","save_plan_success","time_on_page",
]);

export async function POST(req: NextRequest) {
  const guard = guardDemoApi(req, { scope: "analytics", limit: 60, windowMs: 60_000 });
  if (guard) return guard;

  let body: Record<string, unknown>;
  try {
    body = await readJsonBody<Record<string, unknown>>(req, 2_000);
  } catch {
    return NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }

  if (typeof body.event !== "string" || !ALLOWED_EVENTS.has(body.event)) {
    return NextResponse.json({ error: "Unknown event." }, { status: 400 });
  }

  try {
    const res = await fetch(`${getPythonApiUrl()}/api/analytics`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await readUpstreamJson(res);
    return NextResponse.json(data, { status: res.status });
  } catch (error) {
    return backendUnavailable(error);
  }
}

export async function GET(req: NextRequest) {
  try {
    const auth = req.headers.get("authorization") ?? "";
    const res = await fetch(`${getPythonApiUrl()}/api/analytics/summary`, {
      headers: { Authorization: auth },
    });
    const data = await readUpstreamJson(res);
    return NextResponse.json(data, { status: res.status });
  } catch (error) {
    return backendUnavailable(error);
  }
}
