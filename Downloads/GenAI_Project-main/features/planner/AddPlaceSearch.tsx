"use client";

/* eslint-disable @typescript-eslint/no-explicit-any */
import { useState } from "react";
import { ensureAMapPlugins, loadAMap, AMAP_KEY } from "@/lib/amap";
import type { PickedPlace } from "./AmapDayMap";

const CITY_CN: Record<string, string> = {
  Shanghai: "上海", Chengdu: "成都", Guilin: "桂林", Shenzhen: "深圳",
  Beijing: "北京", Hangzhou: "杭州", "Xi'an": "西安", Xian: "西安",
};

export function AddPlaceSearch({
  city,
  onPick,
}: {
  city: string;
  onPick: (place: PickedPlace) => void;
}) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const runSearch = async () => {
    const q = query.trim();
    if (!q) return;
    if (!AMAP_KEY) {
      setMessage("Search unavailable — Amap key not set.");
      return;
    }
    setLoading(true);
    setMessage(null);
    try {
      const AMap = (await loadAMap()) as any;
      await ensureAMapPlugins(AMap, ["AMap.PlaceSearch"]);
      const ps = new AMap.PlaceSearch({ city: CITY_CN[city] ?? city, citylimit: true, pageSize: 8 });
      ps.search(q, (status: string, result: any) => {
        setLoading(false);
        const pois = result?.poiList?.pois;
        if (status === "complete" && pois?.length) {
          setResults(pois);
        } else {
          setResults([]);
          setMessage("No results in this city.");
        }
      });
    } catch {
      setLoading(false);
      setMessage("Search failed, try again.");
    }
  };

  const pick = async (poi: any) => {
    if (poi?.location?.lng == null || poi?.location?.lat == null) {
      setMessage("That place has no map location — try another result.");
      return;
    }
    const address = [poi.cityname, poi.adname, poi.address].filter(Boolean).join("");
    setResults([]);
    setQuery("");
    setMessage(null);

    // optimistically add with Chinese name, then update title once translated
    let englishName: string = poi.name;
    try {
      const demoCode = sessionStorage.getItem("gochina-demo-access-code") ?? "";
      const res = await fetch("/api/translate-place", {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-demo-access-code": demoCode },
        body: JSON.stringify({ name: poi.name, address }),
      });
      if (res.ok) {
        const data = await res.json();
        if (typeof data.english === "string" && data.english) englishName = data.english;
      }
    } catch {
      // soft-fail: keep Chinese name
    }

    onPick({
      title: englishName,
      chineseName: poi.name,
      chineseAddress: address || undefined,
      lng: poi.location.lng,
      lat: poi.location.lat,
    });
  };

  return (
    <div className="relative">
      <div className="flex gap-2">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") runSearch(); }}
          placeholder="Search a place to add (e.g. Yu Garden)"
          className="stationery-input flex-1"
        />
        <button
          onClick={runSearch}
          disabled={loading || !query.trim()}
          className="mono-label shrink-0 rounded-full bg-wallet-ink px-4 py-2 text-xs text-wallet-paper hover:bg-wallet-clay disabled:opacity-40"
        >
          {loading ? "..." : "Search"}
        </button>
      </div>

      {message && <p className="mt-2 text-xs text-wallet-muted">{message}</p>}

      {results.length > 0 && (
        <ul className="absolute z-20 mt-2 max-h-72 w-full overflow-y-auto rounded-xl border border-wallet-line bg-white shadow-lg">
          {results.map((poi, i) => (
            <li key={poi.id ?? i}>
              <button
                onClick={() => pick(poi)}
                className="flex w-full items-start gap-3 px-4 py-3 text-left hover:bg-wallet-receipt"
              >
                <span className="mono-label mt-0.5 text-xs text-wallet-muted">+</span>
                <span className="min-w-0">
                  <span className="block truncate text-sm font-medium text-wallet-ink">{poi.name}</span>
                  <span className="block truncate text-xs text-wallet-muted">
                    {[poi.adname, poi.address].filter(Boolean).join(" · ")}
                  </span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
