"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const routes = [
  { href: "/", label: "Home", visible: true },
  { href: "/dashboard", label: "Trips", visible: false },
  { href: "/planner", label: "Plan", visible: true },
  { href: "/assistant", label: "Assist", visible: true },
  { href: "/cards", label: "Cards", visible: true },
  { href: "/toolkit", label: "Toolkits", visible: true },
];

function isActive(pathname: string, href: string) {
  return href === "/" ? pathname === "/" : pathname.startsWith(href);
}

interface MainNavProps {
  placement?: "desktop" | "mobile";
}

export function MainNav({ placement = "desktop" }: MainNavProps) {
  const pathname = usePathname();
  const visibleRoutes = routes.filter((route) => route.visible);

  if (placement === "mobile") {
    return (
      <nav
        aria-label="Primary navigation"
        className="fixed inset-x-0 bottom-0 z-30 border-t border-shell-border bg-wallet-paper/96 px-2 pb-[max(0.5rem,env(safe-area-inset-bottom))] pt-2 shadow-wallet backdrop-blur md:hidden"
      >
        <div className="mx-auto grid max-w-2xl grid-cols-5 gap-1 overflow-hidden">
          {visibleRoutes.map((route) => {
            const active = isActive(pathname, route.href);

            return (
              <Link
                aria-current={active ? "page" : undefined}
                className={[
                  "flex min-h-[44px] min-w-0 items-center justify-center overflow-hidden rounded-full px-1 text-center text-xs font-semibold transition-colors",
                  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-shell-accent",
                  active
                    ? "bg-shell-text text-shell-surface"
                    : "text-shell-muted active:bg-shell-accentSoft active:text-shell-text",
                ].join(" ")}
                href={route.href}
                key={route.href}
              >
                {route.label}
              </Link>
            );
          })}
        </div>
      </nav>
    );
  }

  return (
    <nav
      aria-label="Primary navigation"
      className="absolute left-1/2 top-1/2 hidden -translate-x-1/2 -translate-y-1/2 items-center gap-8 md:flex"
    >
      {visibleRoutes.map((route) => {
        const active = isActive(pathname, route.href);

        return (
          <Link
            aria-current={active ? "page" : undefined}
            className={[
              "inline-flex min-h-[44px] items-center border-b-2 px-0 text-base font-medium transition-colors",
              "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-shell-accent",
              active
                ? "border-wallet-ink font-semibold text-wallet-ink"
                : "border-transparent text-shell-text hover:text-wallet-clay",
            ].join(" ")}
            href={route.href}
            key={route.href}
          >
            {route.label}
          </Link>
        );
      })}
    </nav>
  );
}
