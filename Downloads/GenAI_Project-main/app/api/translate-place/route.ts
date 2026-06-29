import { type NextRequest, NextResponse } from "next/server";

import {
  apiRequestError,
  guardDemoApi,
  readJsonBody,
} from "@/lib/server/api-security";
import { getDeepSeekConfig } from "@/lib/server/deepseek";

// Translates a Chinese place name to an English name + pinyin via DeepSeek, so
// user-added places match the bilingual format of the AI itinerary. The key stays
// on the server. Soft-fails (caller keeps the Chinese name) on any error.

export const maxDuration = 20;

const SYSTEM_PROMPT = `You translate Chinese place names to English for travellers in China.
Return ONLY JSON: {"english":"...","pinyin":"..."}.
- english: the place's established English name when one exists (豫园→Yu Garden, 外滩→The Bund, 南京路步行街→Nanjing Road Pedestrian Street); otherwise a clear, concise English rendering.
- pinyin: Hanyu Pinyin (with tone marks) for the Chinese name.
Keep it concise; no extra commentary.`;

function parseJsonObject(content: string): { english?: unknown; pinyin?: unknown } | null {
  try {
    return JSON.parse(content);
  } catch {
    const match = content.match(/\{[\s\S]*\}/);
    if (!match) return null;
    try {
      return JSON.parse(match[0]);
    } catch {
      return null;
    }
  }
}

export async function POST(req: NextRequest) {
  const guard = guardDemoApi(req, { scope: "translate-place", limit: 12 });
  if (guard) return guard;

  const { apiKey, baseUrl, model } = getDeepSeekConfig();
  if (!apiKey) {
    return NextResponse.json({ error: "Translation not configured." }, { status: 503 });
  }

  let body: { name?: unknown; address?: unknown };
  try {
    body = await readJsonBody(req, 8_192);
  } catch (error) {
    return apiRequestError(error) ?? NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }
  const name = typeof body.name === "string" ? body.name.trim() : "";
  if (!name || name.length > 200) {
    return NextResponse.json({ error: "name must be between 1 and 200 characters." }, { status: 400 });
  }
  const address = typeof body.address === "string" ? body.address.trim() : "";
  if (address.length > 500) {
    return NextResponse.json({ error: "address must not exceed 500 characters." }, { status: 400 });
  }

  try {
    const upstream = await fetch(`${baseUrl}/chat/completions`, {
      method: "POST",
      headers: { Authorization: `Bearer ${apiKey}`, "Content-Type": "application/json" },
      body: JSON.stringify({
        model,
        messages: [
          { role: "system", content: SYSTEM_PROMPT },
          { role: "user", content: address ? `${name}（${address}）` : name },
        ],
        temperature: 0.2,
        max_tokens: 800,
        response_format: { type: "json_object" },
      }),
      signal: AbortSignal.timeout(15_000),
    });
    if (!upstream.ok) {
      return NextResponse.json({ error: "Upstream error" }, { status: 502 });
    }
    const data = await upstream.json();
    const content: string = data?.choices?.[0]?.message?.content ?? "";
    const parsed = parseJsonObject(content);
    if (!parsed) {
      return NextResponse.json({ error: "Malformed translation" }, { status: 422 });
    }
    return NextResponse.json({
      english: typeof parsed.english === "string" ? parsed.english : "",
      pinyin: typeof parsed.pinyin === "string" ? parsed.pinyin : "",
    });
  } catch (error) {
    console.error("Place translation failed:", error);
    return NextResponse.json({ error: "Translation unavailable." }, { status: 502 });
  }
}
