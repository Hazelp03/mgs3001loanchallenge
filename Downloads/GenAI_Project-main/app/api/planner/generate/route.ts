import { type NextRequest, NextResponse } from "next/server";

import {
  backendUnavailable,
  getPythonApiUrl,
  readUpstreamJson,
} from "@/lib/server/python-api";
import {
  apiRequestError,
  ApiRequestError,
  guardDemoApi,
  readJsonBody,
} from "@/lib/server/api-security";

export const maxDuration = 300;

function getUpstreamError(data: unknown) {
  if (data && typeof data === "object") {
    const detail = "detail" in data ? data.detail : undefined;
    const error = "error" in data ? data.error : undefined;

    if (typeof detail === "string") return detail;
    if (typeof error === "string") return error;
  }

  return "Backend error";
}

type PlannerPayload = {
  city: string;
  startDate: string;
  endDate: string;
  budget: number;
  pace: "slow" | "moderate" | "fast";
  interests: string[];
  departureCity: string;
  notes: string;
};

function requiredString(value: unknown, field: string, maxLength: number): string {
  if (typeof value !== "string" || !value.trim() || value.trim().length > maxLength) {
    throw new ApiRequestError(400, `Invalid ${field}.`);
  }
  return value.trim();
}

function isIsoDate(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const [year, month, day] = value.split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  return date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day;
}

function plannerPayload(value: unknown): PlannerPayload {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new ApiRequestError(400, "Invalid request body.");
  }

  const body = value as Record<string, unknown>;
  const city = requiredString(body.city, "city", 80);
  const departureCity = requiredString(body.departureCity, "departure city", 80);
  const startDate = requiredString(body.startDate, "start date", 10);
  const endDate = requiredString(body.endDate, "end date", 10);
  if (!isIsoDate(startDate) || !isIsoDate(endDate) || startDate > endDate) {
    throw new ApiRequestError(400, "Invalid travel dates.");
  }

  const budgetNum = typeof body.budget === "number" ? body.budget : parseFloat(body.budget as string);
  if (isNaN(budgetNum) || budgetNum <= 0) {
    throw new ApiRequestError(400, "Invalid budget.");
  }
  if (!(["slow", "moderate", "fast"] as const).includes(body.pace as PlannerPayload["pace"])) {
    throw new ApiRequestError(400, "Invalid pace.");
  }
  if (!Array.isArray(body.interests) || body.interests.length > 12 ||
      !body.interests.every((item) => typeof item === "string" && item.trim().length <= 60)) {
    throw new ApiRequestError(400, "Invalid interests.");
  }
  if (body.notes != null && (typeof body.notes !== "string" || body.notes.length > 2_000)) {
    throw new ApiRequestError(400, "Invalid notes.");
  }

  return {
    city,
    departureCity,
    startDate,
    endDate,
    budget: budgetNum,
    pace: body.pace as PlannerPayload["pace"],
    interests: body.interests.map((item) => item.trim()).filter(Boolean),
    notes: typeof body.notes === "string" ? body.notes.trim() : "",
  };
}

export async function POST(req: NextRequest) {
  const guard = guardDemoApi(req, { scope: "planner-generate", limit: 6, windowMs: 60_000 });
  if (guard) return guard;

  let body: PlannerPayload;

  try {
    body = plannerPayload(await readJsonBody<unknown>(req, 16_384));
  } catch (error) {
    return apiRequestError(error) ?? NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }

  try {
    const upstream = await fetch(`${getPythonApiUrl()}/api/planner/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(240_000),
    });
    const data = await readUpstreamJson(upstream);

    if (!upstream.ok) {
      return NextResponse.json(
        { error: getUpstreamError(data) },
        { status: upstream.status },
      );
    }

    return NextResponse.json(data);
  } catch (error) {
    return backendUnavailable(error);
  }
}
