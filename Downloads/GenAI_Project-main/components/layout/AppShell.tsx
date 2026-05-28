import type { ReactNode } from "react";
import { MainNav } from "@/components/layout/MainNav";
import { UserButton } from "@/components/layout/UserButton";

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  return (
    <div className="min-h-screen text-shell-text">
      <header className="sticky top-0 z-30 border-b border-shell-border bg-wallet-paper/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-screen-2xl items-center justify-between gap-4 px-5 py-4 md:px-10">
          <a
            className="display-heading text-4xl font-semibold leading-none text-shell-text md:text-5xl"
            href="/"
          >
            <span className="sr-only">GoChina home</span>
            <span aria-hidden="true">
              GoChina
            </span>
          </a>
          <MainNav placement="desktop" />
          <UserButton />
        </div>
      </header>
      <MainNav placement="mobile" />

      <main className="mx-auto min-h-[calc(100vh-188px)] w-full max-w-screen-2xl px-5 pb-28 pt-10 md:px-10 md:pb-16 md:pt-12">
        {children}
      </main>

      <footer className="archive-footer relative z-10 pb-24 md:pb-0">
        <div className="mx-auto flex max-w-screen-2xl flex-col items-center justify-between gap-6 px-5 py-10 md:flex-row md:px-10">
          <p className="display-heading text-4xl font-semibold leading-none text-wallet-ink md:text-5xl">
            GoChina
          </p>
          <nav
            aria-label="Footer navigation"
            className="flex flex-wrap justify-center gap-x-8 gap-y-3 text-sm text-shell-muted"
          >
            <a className="hover:text-wallet-ink" href="#">
              Terms of Service
            </a>
            <a className="hover:text-wallet-ink" href="#">
              Privacy Policy
            </a>
            <a className="hover:text-wallet-ink" href="#">
              Archival Guidelines
            </a>
          </nav>
          <p className="stamp-label text-center text-wallet-muted">
            © 2024 GOCHINA TRAVEL ARCHIVE. ALL RIGHTS RESERVED.
          </p>
        </div>
      </footer>
    </div>
  );
}
