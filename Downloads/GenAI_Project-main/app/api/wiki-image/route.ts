import { type NextRequest, NextResponse } from "next/server";

export async function GET(req: NextRequest) {
  const title = req.nextUrl.searchParams.get("title");
  if (!title) return new NextResponse(null, { status: 400 });

  try {
    const summaryRes = await fetch(
      `https://en.wikipedia.org/api/rest_v1/page/summary/${encodeURIComponent(title)}`,
      { headers: { "Api-User-Agent": "GoChina/1.0 (class project)" } },
    );
    if (!summaryRes.ok) return new NextResponse(null, { status: 404 });

    const data = await summaryRes.json() as { thumbnail?: { source: string } };
    const src = data?.thumbnail?.source;
    if (!src) return new NextResponse(null, { status: 404 });

    // Try 640px (standard Wikimedia thumb size), fall back to original
    const url640 = src.replace(/\/\d+px-/, "/640px-");
    let imgRes = url640 !== src ? await fetch(url640) : null;
    if (!imgRes?.ok) imgRes = await fetch(src);
    if (!imgRes.ok) return new NextResponse(null, { status: 404 });

    const buffer = await imgRes.arrayBuffer();
    const contentType = imgRes.headers.get("content-type") ?? "image/jpeg";
    return new NextResponse(buffer, {
      headers: {
        "Content-Type": contentType,
        "Cache-Control": "public, max-age=86400",
      },
    });
  } catch {
    return new NextResponse(null, { status: 500 });
  }
}
