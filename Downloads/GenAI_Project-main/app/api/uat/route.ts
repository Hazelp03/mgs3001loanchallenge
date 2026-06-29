import { type NextRequest, NextResponse } from "next/server";
import { backendUnavailable, getPythonApiUrl, readUpstreamJson } from "@/lib/server/python-api";
import { ApiRequestError, readJsonBody } from "@/lib/server/api-security";

type UATBody = {
  city: string;
  trip_days: number;
  budget_eur: number;
  satisfaction: number;
  usability: "yes" | "maybe" | "no";
  ai_quality: number;
};

function validateUAT(body: Record<string, unknown>): UATBody {
  const { city, trip_days, budget_eur, satisfaction, usability, ai_quality } = body;
  if (typeof city !== "string" || !city.trim() || city.length > 80)
    throw new ApiRequestError(400, "Invalid city.");
  if (typeof trip_days !== "number" || trip_days < 1 || trip_days > 60)
    throw new ApiRequestError(400, "Invalid trip_days.");
  if (typeof budget_eur !== "number" || isNaN(budget_eur) || budget_eur <= 0)
    throw new ApiRequestError(400, "Invalid budget_eur.");
  if (typeof satisfaction !== "number" || satisfaction < 1 || satisfaction > 5)
    throw new ApiRequestError(400, "Invalid satisfaction.");
  if (!["yes", "maybe", "no"].includes(usability as string))
    throw new ApiRequestError(400, "Invalid usability.");
  if (typeof ai_quality !== "number" || ai_quality < 1 || ai_quality > 5)
    throw new ApiRequestError(400, "Invalid ai_quality.");
  return { city: city.trim(), trip_days, budget_eur, satisfaction, usability: usability as UATBody["usability"], ai_quality };
}

export async function POST(req: NextRequest) {
  let validated: UATBody;
  try {
    const body = await readJsonBody<Record<string, unknown>>(req, 1_000);
    validated = validateUAT(body);
  } catch (error) {
    if (error instanceof ApiRequestError) {
      return NextResponse.json({ error: error.message }, { status: error.status });
    }
    return NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }

  try {
    const res = await fetch(`${getPythonApiUrl()}/api/uat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(validated),
    });
    const data = await readUpstreamJson(res);
    return NextResponse.json(data, { status: res.status });
  } catch (error) {
    return backendUnavailable(error);
  }
}
