import Link from "next/link";
import { PlaceholderPanel } from "@/components/shared/PlaceholderPanel";

const dashboardLinks = [
  {
    href: "/planner",
    label: "Plan Shanghai",
    description: "Set dates, pace, interests, food needs, and must-see places.",
  },
  {
    href: "/assistant",
    label: "Translate and explain",
    description: "Use image, voice, or text when something is unclear.",
  },
  {
    href: "/cards",
    label: "Saved cards",
    description: "Keep important phrases ready for restaurants, taxis, and hotels.",
  },
  {
    href: "/toolkit",
    label: "Travel guide",
    description: "Quick notes for payment, transport, etiquette, and emergencies.",
  },
];

export default function DashboardPage() {
  return (
    <div className="space-y-8">
      <section className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr] lg:items-end">
        <div>
          <p className="mono-label text-shell-accent">
            Trip home
          </p>
          <h1 className="display-heading mt-3 text-4xl font-semibold leading-tight text-shell-text md:text-5xl">
            Everything you need next
          </h1>
          <p className="mt-4 max-w-2xl text-base leading-7 text-shell-muted">
            Move between planning, translation, saved cards, and practical travel notes without a
            crowded home screen.
          </p>
        </div>
        <div className="paper-panel p-5">
          <p className="mono-label text-shell-accent">
            Current trip
          </p>
          <p className="display-heading mt-3 text-2xl font-semibold text-shell-text">
            Shanghai, 4 days
          </p>
          <p className="mt-2 text-sm leading-6 text-shell-muted">
            Moderate pace, food and history, vegetarian options, peanut allergy noted.
          </p>
        </div>
      </section>

      <PlaceholderPanel
        description="Pick the most useful next step. Each area is intentionally short and focused so the app does not become a crowded local-life portal."
        featureName="Choose your next action"
        owner="Trip tools"
        status="available"
        preview={
          <div className="grid gap-3 sm:grid-cols-2">
            {dashboardLinks.map((item) => (
              <Link
                className="paper-link min-h-[96px] rounded-lg p-4 text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-shell-accent"
                href={item.href}
                key={item.href}
              >
                <span className="display-heading text-lg font-semibold text-shell-text">
                  {item.label}
                </span>
                <span className="mt-2 block text-sm leading-6 text-shell-muted">
                  {item.description}
                </span>
              </Link>
            ))}
          </div>
        }
      />

      <section className="grid gap-4 md:grid-cols-3">
        <div className="paper-panel p-5">
          <p className="mono-label text-shell-muted">Cards saved</p>
          <p className="display-heading mt-2 text-4xl font-semibold text-shell-accent">1</p>
        </div>
        <div className="paper-panel p-5">
          <p className="mono-label text-shell-muted">Guide topics</p>
          <p className="display-heading mt-2 text-4xl font-semibold text-shell-accent">2</p>
        </div>
        <div className="paper-panel p-5">
          <p className="mono-label text-shell-muted">Offline priority</p>
          <p className="mt-2 text-sm leading-6 text-shell-muted">Keep key cards readable anytime.</p>
        </div>
      </section>
    </div>
  );
}
