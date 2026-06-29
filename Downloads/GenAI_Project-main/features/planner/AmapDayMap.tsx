"use client";

/* eslint-disable @typescript-eslint/no-explicit-any */
import { useEffect, useRef, useState } from "react";
import { ensureAMapPlugins, loadAMap, AMAP_KEY } from "@/lib/amap";

export interface MapStop {
  id: string;
  title: string;
  chineseName?: string;
  chineseAddress?: string;
  lng?: number;
  lat?: number;
}

export interface PickedPlace {
  title: string;
  chineseName?: string;
  chineseAddress?: string;
  lng: number;
  lat: number;
}

// Amap's city filter expects a Chinese city name / adcode — an English name is
// silently ignored, which lets keyword searches escape to the wrong province.
const CITY_CN: Record<string, string> = {
  Shanghai: "上海",
  Chengdu: "成都",
  Guilin: "桂林",
  Shenzhen: "深圳",
  Beijing: "北京",
  Hangzhou: "杭州",
  "Xi'an": "西安",
  Xian: "西安",
};

const CITY_CENTER: Record<string, [number, number]> = {
  Shanghai: [121.4737, 31.2304],
  Chengdu: [104.0665, 30.5728],
  Guilin: [110.2900, 25.2736],
  Shenzhen: [114.0579, 22.5431],
  Beijing: [116.4074, 39.9042],
  Hangzhou: [120.1551, 30.2741],
  "Xi'an": [108.9398, 34.3416],
  Xian: [108.9398, 34.3416],
};

type MapState = "loading" | "ready" | "empty" | "error" | "nokey";

// Numbered pin marker, coloured to the day accent.
function pinHtml(index: number, accent: string): string {
  return (
    `<div style="display:flex;align-items:center;justify-content:center;` +
    `width:26px;height:26px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);` +
    `background:${accent};box-shadow:0 1px 4px rgba(0,0,0,0.35);border:2px solid #fff;">` +
    `<span style="transform:rotate(45deg);color:#fff;font-size:12px;font-weight:700;` +
    `font-family:ui-monospace,monospace;">${index}</span></div>`
  );
}

export function AmapDayMap({
  stops,
  city,
  accent,
  focus,
  onResolved,
  onAddPlace,
}: {
  stops: MapStop[];
  city: string;
  accent: string;
  focus: { id: string; n: number } | null;
  /** Reports geocoded coordinates back so the parent can cache them on the item. */
  onResolved?: (id: string, lng: number, lat: number) => void;
  /** When provided, tapping the map reverse-geocodes and offers to add the place. */
  onAddPlace?: (place: PickedPlace) => void;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<any>(null);
  const markersRef = useRef<Record<string, any>>({});
  const [state, setState] = useState<MapState>("loading");
  const [resolvedCount, setResolvedCount] = useState(0);
  const [pendingAdd, setPendingAdd] = useState<PickedPlace | null>(null);
  const [resolvingPick, setResolvingPick] = useState(false);

  // keep latest callbacks without re-running the map init effect
  const onResolvedRef = useRef(onResolved);
  const onAddPlaceRef = useRef(onAddPlace);
  onResolvedRef.current = onResolved;
  onAddPlaceRef.current = onAddPlace;

  const confirmAdd = () => {
    if (!pendingAdd) return;
    const place = pendingAdd;
    setPendingAdd(null);
    onAddPlaceRef.current?.(place);
  };

  useEffect(() => {
    let cancelled = false;

    if (!AMAP_KEY) {
      setState("nokey");
      return;
    }

    loadAMap()
      .then(async (AMapNs) => {
        const AMap = AMapNs as any;
        if (cancelled || !containerRef.current) return;

        const map = new AMap.Map(containerRef.current, {
          zoom: 12,
          resizeEnable: true,
          lang: "en", // English basemap — a JS API 1.4 feature (zh_cn | en | zh_en)
          isHotspot: true, // make basemap place labels clickable
        });
        map.setLang?.("en");
        mapRef.current = map;

        const searchCity = CITY_CN[city] ?? city;

        // Translate a Chinese name in the background and update the pending popup.
        const startEagerTranslate = (cnName: string, cnAddress?: string) => {
          (async () => {
            try {
              const demoCode = sessionStorage.getItem("gochina-demo-access-code") ?? "";
              const r = await fetch("/api/translate-place", {
                method: "POST",
                headers: { "Content-Type": "application/json", "x-demo-access-code": demoCode },
                body: JSON.stringify({ name: cnName, address: cnAddress }),
              });
              if (!cancelled && r.ok) {
                const d = await r.json();
                if (typeof d.english === "string" && d.english) {
                  setPendingAdd(prev => prev?.chineseName === cnName ? { ...prev, title: d.english } : prev);
                }
              }
            } catch { /* soft-fail */ }
          })();
        };

        const pickFromLngLat = (lng: number, lat: number) => {
          if (!onAddPlaceRef.current) return;
          setResolvingPick(true);
          let done = false;
          const finish = (place: PickedPlace) => {
            if (cancelled || done) return;
            done = true;
            window.clearTimeout(timeout);
            setResolvingPick(false);
            setPendingAdd(place);
          };
          const timeout = window.setTimeout(() => {
            finish({
              title: "Selected map point",
              lng,
              lat,
            });
          }, 4_500);

          try {
            const geocoder = new AMap.Geocoder({ radius: 300, extensions: "all" });
            geocoder.getAddress([lng, lat], (status: string, result: any) => {
              const regeocode = result?.regeocode;
              const poi = regeocode?.pois?.[0];
              const name = poi?.name || regeocode?.formattedAddress || "Selected map point";
              const point = poi?.location;
              const pickedLng = point?.lng ?? point?.getLng?.() ?? lng;
              const pickedLat = point?.lat ?? point?.getLat?.() ?? lat;
              const address = [poi?.adname, poi?.address].filter(Boolean).join("") || regeocode?.formattedAddress;
              const isCN = /[一-鿿]/.test(name);

              if (status === "complete" && name) {
                finish({
                  title: name,
                  chineseName: isCN ? name : undefined,
                  chineseAddress: address || undefined,
                  lng: pickedLng,
                  lat: pickedLat,
                });
                if (isCN) startEagerTranslate(name, address || undefined);
              } else {
                finish({
                  title: "Selected map point",
                  lng,
                  lat,
                });
              }
            });
          } catch {
            finish({
              title: "Selected map point",
              lng,
              lat,
            });
          }
        };

        // Tap-to-add: labelled basemap POIs use hotspotclick; blank map points
        // fall back to reverse geocoding so any point can become a to-plan item.
        // AMap fires both `click` and `hotspotclick` for labelled POIs in
        // unpredictable order, so we delay the click handler by 100 ms and let
        // hotspotclick cancel it — whichever fires first wins cleanly.
        if (onAddPlaceRef.current) {
          map.on("hotspotclick", (e: any) => {
            if (cancelled) return;
            const name: string = e?.name;
            const ll = e?.lnglat;
            if (!name || !ll) return;
            const lng = ll.lng ?? ll.getLng?.();
            const lat = ll.lat ?? ll.getLat?.();
            if (lng == null || lat == null) return;
            const isCN = /[一-鿿]/.test(name);
            const needsTranslation = isCN && !/[a-zA-Z]{3}/.test(name); // skip if already has English
            setPendingAdd({
              title: name,
              chineseName: isCN && needsTranslation ? name : undefined,
              lng,
              lat,
            });
            if (needsTranslation) startEagerTranslate(name);
          });
        }

        if (stops.length === 0) {
          const fallbackCenter = CITY_CENTER[city];
          if (fallbackCenter && onAddPlaceRef.current) {
            map.setZoomAndCenter(12, fallbackCenter);
            setState("ready");
            return;
          }
          setState("empty");
          return;
        }

        const needsPlaceSearch = stops.some((stop) => stop.lng == null || stop.lat == null);
        let placeSearch: any | null = null;
        if (needsPlaceSearch) {
          try {
            await ensureAMapPlugins(AMap, ["AMap.PlaceSearch"]);
            if (cancelled) return;
            placeSearch = new AMap.PlaceSearch({ city: searchCity, citylimit: true, pageSize: 1 });
          } catch {
            placeSearch = null;
          }
        }

        // Resolve each stop to coordinates; keep results in stop order for the route line.
        const coordsByIndex: (any | null)[] = new Array(stops.length).fill(null);
        let pending = stops.length;

        const placeMarker = (idx: number, stop: MapStop, position: number[]) => {
          coordsByIndex[idx] = position;
          const marker = new AMap.Marker({
            position,
            map,
            // 1.4-style: offset positions the content's top-left relative to the point,
            // so (-13,-26) puts the 26×26 pin's bottom-centre on the coordinate.
            offset: new AMap.Pixel(-13, -26),
            content: pinHtml(idx + 1, accent),
            title: stop.title,
          });
          marker.on("click", () => map.setZoomAndCenter(15, position));
          markersRef.current[stop.id] = marker;
        };

        const finalize = () => {
          if (cancelled) return;
          const ordered = coordsByIndex.filter((c): c is any => c !== null);
          if (ordered.length === 0) {
            const fallbackCenter = CITY_CENTER[city];
            if (fallbackCenter && onAddPlaceRef.current) {
              map.setZoomAndCenter(12, fallbackCenter);
              setState("ready");
              return;
            }
            setState("error");
            return;
          }
          if (ordered.length >= 2) {
            new AMap.Polyline({
              path: ordered,
              map,
              strokeColor: accent,
              strokeWeight: 4,
              strokeOpacity: 0.85,
              lineJoin: "round",
              showDir: true,
            });
          }
          map.setFitView(null, false, [40, 40, 40, 40]);
          setState("ready");
        };

        const step = () => {
          pending -= 1;
          if (pending === 0) finalize();
        };

        stops.forEach((stop, idx) => {
          let settled = false;
          const finishStop = () => {
            if (settled) return;
            settled = true;
            window.clearTimeout(timeout);
            step();
          };
          const timeout = window.setTimeout(finishStop, 5_500);

          // Use cached coordinates when present — instant, no extra geocoding.
          if (stop.lng != null && stop.lat != null) {
            placeMarker(idx, stop, [stop.lng, stop.lat]);
            setResolvedCount((n) => n + 1);
            finishStop();
            return;
          }
          // Chinese name matches Amap precisely; English title is a weak fallback.
          if (!placeSearch) {
            finishStop();
            return;
          }
          const keyword = stop.chineseName || stop.title;
          placeSearch.search(keyword, (status: string, result: any) => {
            if (!cancelled && status === "complete" && result?.poiList?.pois?.length
                && result.poiList.pois[0]?.location?.lng != null
                && result.poiList.pois[0]?.location?.lat != null) {
              const poi = result.poiList.pois[0];
              const position = [poi.location.lng, poi.location.lat];
              placeMarker(idx, stop, position);
              setResolvedCount((n) => n + 1);
              onResolvedRef.current?.(stop.id, poi.location.lng, poi.location.lat);
            }
            finishStop();
          });
        });
      })
      .catch(() => {
        if (!cancelled) setState("error");
      });

    return () => {
      cancelled = true;
      if (mapRef.current) {
        mapRef.current.destroy?.();
        mapRef.current = null;
      }
      markersRef.current = {};
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Pan/zoom to a stop when its "Map" button is pressed.
  useEffect(() => {
    if (!focus || !mapRef.current) return;
    const marker = markersRef.current[focus.id];
    if (marker) {
      mapRef.current.setZoomAndCenter(15, marker.getPosition());
    }
  }, [focus]);

  return (
    <div className="relative w-full overflow-hidden rounded-xl border border-wallet-line" style={{ height: 320 }}>
      <div ref={containerRef} className="h-full w-full" />

      {/* tap-to-add confirmation */}
      {pendingAdd && (
        <div className="absolute inset-x-3 top-3 z-10 flex items-center gap-3 rounded-xl bg-white/95 px-4 py-3 shadow-lg backdrop-blur-sm">
          <div className="min-w-0 flex-1">
            <p className="mono-label text-[10px] text-wallet-muted">ADD TO TO-PLAN</p>
            <p className="truncate text-sm font-medium text-wallet-ink">{pendingAdd.title}</p>
            {pendingAdd.chineseName &&
              pendingAdd.chineseName !== pendingAdd.title &&
              !/[a-zA-Z]/.test(pendingAdd.chineseName) && (
              <p className="truncate text-xs text-wallet-muted">{pendingAdd.chineseName}</p>
            )}
          </div>
          <button
            onClick={confirmAdd}
            className="mono-label shrink-0 rounded-full bg-wallet-ink px-3 py-1.5 text-xs text-wallet-paper hover:bg-wallet-clay"
          >
            Add
          </button>
          <button
            onClick={() => setPendingAdd(null)}
            className="shrink-0 text-wallet-muted hover:text-wallet-ink text-lg leading-none"
            aria-label="Cancel"
          >
            ✕
          </button>
        </div>
      )}

      {onAddPlace && state === "ready" && !pendingAdd && (
        <div className="absolute bottom-3 left-3 z-10 rounded-full bg-white/90 px-3 py-1.5 shadow backdrop-blur-sm">
          <p className="mono-label text-[10px] text-wallet-muted">
            {resolvingPick ? "Finding nearby place..." : "Tap a place or map point to add it"}
          </p>
        </div>
      )}

      {state !== "ready" && (
        <div className="absolute inset-0 flex items-center justify-center bg-wallet-receipt px-6 text-center">
          {state === "loading" && (
            <p className="mono-label text-xs text-wallet-muted">
              Loading map · {resolvedCount}/{stops.length} located
            </p>
          )}
          {state === "empty" && (
            <p className="mono-label text-xs text-wallet-muted">No stops to map for this day</p>
          )}
          {state === "nokey" && (
            <p className="text-xs text-wallet-muted">
              Map unavailable — set <code className="font-mono">NEXT_PUBLIC_AMAP_KEY</code> to enable the Amap view.
            </p>
          )}
          {state === "error" && (
            <p className="text-xs text-wallet-muted">
              Could not load the map for these locations.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
