"use client";

import { useRef, useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { track } from "@/lib/analytics";

const CITIES = ["Shanghai", "Chengdu", "Guilin", "Shenzhen"] as const;

const CITY_TAGS: Record<string, string> = {
  Shanghai: "Art Deco · Skyline · World-class food",
  Chengdu: "Giant pandas · Sichuan cuisine · Teahouses",
  Guilin: "Karst mountains · Li River · Rice terraces",
  Shenzhen: "Tech city · Architecture · Hong Kong access",
};

// ─── date picker ──────────────────────────────────────────────────────────────

const MONTH_NAMES = [
  "January","February","March","April","May","June",
  "July","August","September","October","November","December",
];
const DAY_NAMES = ["Su","Mo","Tu","We","Th","Fr","Sa"];

function DatePicker({ value, onChange, emptyLabel }: {
  value: string; onChange: (v: string) => void; emptyLabel: string;
}) {
  const [open, setOpen] = useState(false);
  const wrapperRef = useRef<HTMLDivElement>(null);
  const today = new Date();
  const parsed = value ? new Date(value + "T00:00:00") : null;
  const [viewYear, setViewYear] = useState(parsed?.getFullYear() ?? today.getFullYear());
  const [viewMonth, setViewMonth] = useState(parsed?.getMonth() ?? today.getMonth());

  const handleBlur = (e: React.FocusEvent) => {
    if (!wrapperRef.current?.contains(e.relatedTarget as Node)) setOpen(false);
  };
  const prevMonth = () => viewMonth === 0 ? (setViewMonth(11), setViewYear(y => y - 1)) : setViewMonth(m => m - 1);
  const nextMonth = () => viewMonth === 11 ? (setViewMonth(0), setViewYear(y => y + 1)) : setViewMonth(m => m + 1);

  const firstDayOfWeek = new Date(viewYear, viewMonth, 1).getDay();
  const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();

  const selectDay = (day: number) => {
    const m = String(viewMonth + 1).padStart(2, "0");
    const d = String(day).padStart(2, "0");
    onChange(`${viewYear}-${m}-${d}`);
    setOpen(false);
  };

  const isSelected = (day: number) =>
    parsed?.getFullYear() === viewYear && parsed?.getMonth() === viewMonth && parsed?.getDate() === day;
  const isToday = (day: number) =>
    today.getFullYear() === viewYear && today.getMonth() === viewMonth && today.getDate() === day;

  return (
    <div ref={wrapperRef} className="relative" onBlur={handleBlur}>
      <button
        type="button"
        onClick={() => setOpen(o => !o)}
        className="stationery-input flex w-full cursor-pointer items-center justify-between text-left"
      >
        <span className={value ? "text-wallet-ink" : "text-wallet-muted/50"}>
          {value ? value.replace(/-/g, "/") : emptyLabel}
        </span>
        <svg className="h-4 w-4 shrink-0 text-wallet-muted" fill="none" stroke="currentColor" strokeWidth={1.5} viewBox="0 0 24 24">
          <rect x="3" y="4" width="18" height="18" rx="2" /><path d="M16 2v4M8 2v4M3 10h18" />
        </svg>
      </button>

      {open && (
        <div className="absolute left-0 top-full mt-2 w-72 rounded-xl border border-wallet-line bg-wallet-paper p-4 shadow-xl" style={{ zIndex: 9999 }}>
          <div className="mb-3 flex items-center justify-between">
            <button type="button" onClick={prevMonth} className="tactile-action flex h-7 w-7 items-center justify-center rounded-full hover:bg-wallet-receipt text-wallet-ink">‹</button>
            <span className="mono-label text-sm text-wallet-ink">{MONTH_NAMES[viewMonth]} {viewYear}</span>
            <button type="button" onClick={nextMonth} className="tactile-action flex h-7 w-7 items-center justify-center rounded-full hover:bg-wallet-receipt text-wallet-ink">›</button>
          </div>
          <div className="mb-1" style={{ display:"grid", gridTemplateColumns:"repeat(7,1fr)", textAlign:"center" }}>
            {DAY_NAMES.map(d => <span key={d} className="mono-label py-1 text-xs text-wallet-muted">{d}</span>)}
          </div>
          <div style={{ display:"grid", gridTemplateColumns:"repeat(7,1fr)", textAlign:"center", rowGap:"2px" }}>
            {Array.from({ length: firstDayOfWeek }).map((_, i) => <span key={`b${i}`} />)}
            {Array.from({ length: daysInMonth }, (_, i) => i + 1).map(day => (
              <button
                key={day} type="button" onClick={() => selectDay(day)}
                className={`mx-auto flex h-8 w-8 items-center justify-center rounded-full text-sm transition-colors
                  ${isSelected(day) ? "bg-wallet-ink text-wallet-paper font-medium"
                  : isToday(day)    ? "border border-wallet-ink text-wallet-ink"
                  : "text-wallet-ink hover:bg-wallet-receipt"}`}
              >{day}</button>
            ))}
          </div>
          <div className="mt-3 flex justify-center gap-2 border-t border-wallet-line pt-3">
            {[2025, 2026, 2027].map(y => (
              <button key={y} type="button" onClick={() => setViewYear(y)}
                className={`mono-label rounded px-2 py-1 text-xs transition-colors
                  ${viewYear === y ? "bg-wallet-ink text-wallet-paper" : "text-wallet-muted hover:bg-wallet-receipt"}`}
              >{y}</button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ─── main form ────────────────────────────────────────────────────────────────

const INTEREST_OPTIONS = ["food","history","art","nature","shopping","photography","architecture","adventure"] as const;
type Pace = "slow" | "moderate" | "fast";
const DEMO_ACCESS_CODE_STORAGE_KEY = "gochina-demo-access-code";

export function PlannerMount() {
  const router = useRouter();
  const [city, setCity]           = useState<string>("Shanghai");
  const [departureCity, setDepartureCity] = useState("London");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate]     = useState("");
  const [budget, setBudget]       = useState<string>("");
  const [pace, setPace]           = useState<Pace>("moderate");
  const [interests, setInterests] = useState<string[]>([]);
  const [notes, setNotes]         = useState("");
  const [demoAccessCode, setDemoAccessCode] = useState("");
  const [error, setError]         = useState<string | null>(null);

  useEffect(() => { track("planner_view"); }, []);

  const toggleInterest = (i: string) =>
    setInterests(prev => prev.includes(i) ? prev.filter(x => x !== i) : [...prev, i]);

  const handleGenerate = () => {
    if (!startDate || !endDate) { setError("Please fill in your travel dates."); return; }
    if (endDate <= startDate)   { setError("Departure date must be after arrival date."); return; }
    const budgetNum = parseFloat(budget);
    if (!budget || isNaN(budgetNum) || budgetNum <= 0) { setError("Please enter a valid budget in EUR."); return; }
    if (!demoAccessCode.trim()) { setError("Please enter the demo access code."); return; }
    setError(null);
    sessionStorage.setItem(DEMO_ACCESS_CODE_STORAGE_KEY, demoAccessCode.trim());
    const tripDays = startDate && endDate
      ? Math.round((new Date(endDate).getTime() - new Date(startDate).getTime()) / 86400000)
      : 0;
    track("form_submit", { budget_eur: parseFloat(budget), trip_days: tripDays, interests_count: interests.length }, city);

    const qs = new URLSearchParams({
      city,
      startDate,
      endDate,
      budget,
      pace,
      interests: interests.join(","),
      departureCity,
      notes,
    });
    router.push(`/planner/result?${qs.toString()}`);
  };

  return (
    <div className="archive-enter">
      <div className="grid gap-12 lg:grid-cols-12 lg:items-start">
        {/* ── Left: form ── */}
        <section className="lg:col-span-7">
          <header className="max-w-3xl">
            <div className="flex flex-wrap items-center gap-4">
              <span className="stamp-label text-wallet-muted">EST. 2024 / TRAVEL ASSISTANT / CHINA</span>
              <span className="stamp-label rounded-sm bg-wallet-ink px-2 py-1 text-wallet-paper">AI</span>
            </div>
            <h1 className="display-heading mt-8 border-b border-wallet-line pb-5 text-6xl font-semibold italic leading-[0.94] text-wallet-ink md:text-7xl">
              Plan Journey
            </h1>
            <p className="mt-8 max-w-2xl text-xl leading-9 text-shell-text">
              Curate your next expedition. Fill out the details below to generate a tailored
              itinerary based on our archival insights.
            </p>
          </header>

          <form
            className="mt-14 grid gap-x-10 gap-y-10 md:grid-cols-2"
            onSubmit={e => { e.preventDefault(); handleGenerate(); }}
          >
            {/* Destination */}
            <div className="md:col-span-2">
              <span className="mono-label block mb-3 text-wallet-muted">DESTINATION</span>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                {CITIES.map(c => (
                  <button key={c} type="button" onClick={() => setCity(c)}
                    className={`tactile-action rounded-md border px-3 py-3 text-left transition-colors ${
                      city === c ? "border-wallet-ink bg-wallet-ink text-wallet-paper" : "border-wallet-line bg-transparent text-wallet-ink hover:border-wallet-ink"
                    }`}
                  >
                    <p className="mono-label text-xs">{c.toUpperCase()}</p>
                    <p className="mt-1 text-xs leading-4 opacity-70">{CITY_TAGS[c]}</p>
                  </button>
                ))}
              </div>
            </div>

            {/* Departing from */}
            <label className="stationery-field">
              <span className="mono-label block text-wallet-muted">DEPARTING FROM</span>
              <input className="stationery-input" value={departureCity} onChange={e => setDepartureCity(e.target.value)} type="text" />
            </label>

            {/* Arrival date */}
            <div className="stationery-field">
              <span className="mono-label block mb-2 text-wallet-muted">ARRIVAL IN CHINA</span>
              <DatePicker value={startDate} onChange={setStartDate} emptyLabel="YYYY/MM/DD" />
            </div>

            {/* Departure date */}
            <div className="stationery-field">
              <span className="mono-label block mb-2 text-wallet-muted">DEPARTURE FROM CHINA</span>
              <DatePicker value={endDate} onChange={setEndDate} emptyLabel="YYYY/MM/DD" />
              {startDate && endDate && endDate > startDate && (
                <p className="mono-label mt-2 text-xs text-wallet-clay">
                  {Math.round((new Date(endDate).getTime() - new Date(startDate).getTime()) / 86400000)} days
                </p>
              )}
            </div>

            {/* Budget */}
            <div className="stationery-field">
              <span className="mono-label block mb-3 text-wallet-muted">BUDGET (EUR)</span>
              <div className="stationery-input flex items-center gap-2">
                <span className="mono-label text-wallet-muted">€</span>
                <input
                  type="number"
                  min="1"
                  step="any"
                  placeholder="e.g. 2000"
                  value={budget}
                  onChange={e => setBudget(e.target.value)}
                  className="w-full bg-transparent outline-none mono-label text-wallet-ink placeholder:text-wallet-muted/50"
                />
              </div>
            </div>

            {/* Pace */}
            <div className="stationery-field">
              <span className="mono-label block mb-3 text-wallet-muted">PACE</span>
              <div className="flex gap-2">
                {(["slow","moderate","fast"] as Pace[]).map(p => (
                  <button key={p} type="button" onClick={() => setPace(p)}
                    className={`flex-1 tactile-action rounded border py-2 text-xs mono-label transition-colors ${
                      pace === p ? "border-wallet-ink bg-wallet-ink text-wallet-paper" : "border-wallet-line text-wallet-ink hover:border-wallet-ink"
                    }`}
                  >{p.charAt(0).toUpperCase() + p.slice(1)}</button>
                ))}
              </div>
            </div>

            {/* Interests */}
            <div className="md:col-span-2">
              <span className="mono-label block mb-3 text-wallet-muted">INTERESTS (OPTIONAL)</span>
              <div className="flex flex-wrap gap-2">
                {INTEREST_OPTIONS.map(i => (
                  <button key={i} type="button" onClick={() => toggleInterest(i)}
                    className={`stamp-label tactile-action rounded-full border px-4 py-1.5 transition-colors ${
                      interests.includes(i) ? "border-wallet-ink bg-wallet-ink text-wallet-paper" : "border-wallet-line text-wallet-ink hover:border-wallet-ink"
                    }`}
                  >{i}</button>
                ))}
              </div>
            </div>

            {/* Notes */}
            <label className="stationery-field md:col-span-2">
              <span className="mono-label block text-wallet-muted">NOTES (OPTIONAL)</span>
              <textarea className="stationery-input min-h-[72px] w-full resize-none" value={notes} onChange={e => setNotes(e.target.value)} />
            </label>

            <label className="stationery-field md:col-span-2">
              <span className="mono-label block text-wallet-muted">DEMO ACCESS CODE</span>
              <input
                className="stationery-input"
                value={demoAccessCode}
                onChange={e => setDemoAccessCode(e.target.value)}
                type="password"
                autoComplete="off"
              />
            </label>

            {error && <p className="md:col-span-2 text-sm text-wallet-clay">{error}</p>}

            <div className="pt-4 md:col-span-2">
              <button
                className="mono-label tactile-action inline-flex min-h-[56px] items-center justify-center gap-4 rounded-full bg-wallet-ink px-8 text-wallet-paper transition-colors hover:bg-wallet-clay focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-shell-accent"
                type="submit"
              >
                Generate Itinerary
                <span aria-hidden="true" className="text-lg leading-none">→</span>
              </button>
            </div>
          </form>
        </section>

        {/* ── Right: decorative card stack ── */}
        <aside className="relative lg:col-span-5 lg:pt-12" aria-label="Destination preview">
          <div className="relative mx-auto min-h-[34rem] max-w-[34rem] lg:ml-auto">
            <div className="archive-card paper-settle archive-enter-delay-1 absolute left-2 top-8 h-[23rem] w-[88%] rotate-[-2deg] bg-wallet-receipt p-6 text-right text-wallet-muted" />
            <div className="archive-card paper-settle archive-enter-delay-2 absolute right-4 top-16 h-[22rem] w-[82%] rotate-[2deg] bg-wallet-clay p-6" />
            <article className="archive-card ticket-cutout paper-settle archive-enter-delay-3 relative z-10 ml-auto mt-8 min-h-[24rem] w-full bg-wallet-ticket p-7 pt-16">
              <span className="ticket-glint" aria-hidden="true" />
              <span className="corner-stamp stamp-label stamp-pulse right-7 top-8 h-16 w-16 rounded-xl">
                {city.slice(0, 3).toUpperCase()}{"\n"}001
              </span>
              <p className="stamp-label text-wallet-ink">ARCHIVAL DRAFT</p>
              <h2 className="display-heading mt-4 max-w-xs text-4xl font-medium leading-tight text-wallet-ink">{city}</h2>
              <p className="mt-3 max-w-sm text-lg leading-7 text-wallet-ink/82">
                Fill in your trip details to generate a tailored itinerary.
              </p>
              <div className="mt-14 flex items-end justify-between border-t border-wallet-ink/20 pt-5">
                <p className="mono-label text-wallet-ink">Awaiting details</p>
              </div>
            </article>
          </div>
        </aside>
      </div>
    </div>
  );
}
