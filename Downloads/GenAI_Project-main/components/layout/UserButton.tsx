"use client";

import { useState } from "react";
import { useAuth } from "@/hooks/useAuth";
import { AuthModal } from "@/features/auth/AuthModal";

export function UserButton() {
  const { user, loading, logout } = useAuth();
  const [showAuth, setShowAuth]   = useState(false);
  const [showMenu, setShowMenu]   = useState(false);

  if (loading) return <div className="h-9 w-9 rounded-full bg-wallet-line animate-pulse" />;

  if (!user) return (
    <>
      <button
        onClick={() => setShowAuth(true)}
        className="mono-label hidden md:inline-flex items-center gap-2 rounded-full border border-wallet-line px-4 py-2 text-xs text-wallet-ink hover:border-wallet-ink transition-colors"
      >
        Sign in
      </button>
      {showAuth && <AuthModal onClose={() => setShowAuth(false)} />}
    </>
  );

  return (
    <div className="relative hidden md:block">
      <button
        onClick={() => setShowMenu(m => !m)}
        className="flex items-center gap-2 rounded-full border border-wallet-line px-3 py-1.5 text-xs text-wallet-ink hover:border-wallet-ink transition-colors"
      >
        <span className="flex h-6 w-6 items-center justify-center rounded-full bg-wallet-ink text-wallet-paper text-xs font-bold">
          {user.name.charAt(0).toUpperCase()}
        </span>
        <span className="mono-label max-w-[100px] truncate">{user.name}</span>
      </button>

      {showMenu && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setShowMenu(false)} />
          <div className="absolute right-0 top-full z-50 mt-2 w-44 rounded-xl border border-wallet-line bg-white shadow-xl p-1">
            <p className="px-3 py-2 text-xs text-wallet-muted truncate">{user.email}</p>
            <hr className="border-wallet-line my-1" />
            <button
              onClick={() => { logout(); setShowMenu(false); }}
              className="w-full rounded-lg px-3 py-2 text-left text-xs text-wallet-clay hover:bg-wallet-receipt transition-colors"
            >
              Sign out
            </button>
          </div>
        </>
      )}
    </div>
  );
}
