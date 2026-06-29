"use client";

function getSessionId(): string {
  if (typeof window === "undefined") return "";
  let sid = sessionStorage.getItem("gochina_sid");
  if (!sid) {
    sid = crypto.randomUUID();
    sessionStorage.setItem("gochina_sid", sid);
  }
  return sid;
}

export function track(
  event: string,
  properties: Record<string, unknown> = {},
  city?: string,
): void {
  if (typeof window === "undefined") return;
  const payload = {
    event,
    session_id: getSessionId(),
    city: city ?? null,
    properties,
  };
  // fire-and-forget — never block the UI
  fetch("/api/analytics", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }).catch(() => {});
}
