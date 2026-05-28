"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/hooks/useAuth";

interface Props {
  onClose: () => void;
  onSuccess?: () => void;
}

export function AuthModal({ onClose, onSuccess }: Props) {
  const { login, register } = useAuth();
  const [mode, setMode]       = useState<"login" | "register">("login");
  const [email, setEmail]     = useState("");
  const [password, setPassword] = useState("");
  const [name, setName]       = useState("");
  const [error, setError]     = useState<string | null>(null);
  const [busy, setBusy]       = useState(false);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);

  const handleSubmit = async () => {
    setError(null);
    setBusy(true);
    const err = mode === "login"
      ? await login(email, password)
      : await register(email, password, name);
    setBusy(false);
    if (err) { setError(err); return; }
    onSuccess?.();
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ background: "rgba(0,0,0,0.5)" }}
      onClick={onClose}
    >
      <div
        className="w-full max-w-sm rounded-3xl bg-white p-8 shadow-2xl"
        onClick={e => e.stopPropagation()}
      >
        {/* header */}
        <div className="mb-6 flex items-start justify-between">
          <div>
            <h2 className="text-xl font-semibold text-wallet-ink">
              {mode === "login" ? "Sign in" : "Create account"}
            </h2>
            <p className="mt-1 text-xs text-wallet-muted">GoChina Travel Planner</p>
          </div>
          <button onClick={onClose} className="text-wallet-muted hover:text-wallet-ink text-xl leading-none">✕</button>
        </div>

        <div className="space-y-3">
          {mode === "register" && (
            <input
              className="stationery-input w-full"
              placeholder="Your name"
              value={name}
              onChange={e => setName(e.target.value)}
              autoFocus
            />
          )}
          <input
            className="stationery-input w-full"
            type="email"
            placeholder="Email"
            value={email}
            onChange={e => setEmail(e.target.value)}
            autoFocus={mode === "login"}
          />
          <input
            className="stationery-input w-full"
            type="password"
            placeholder="Password (min 6 chars)"
            value={password}
            onChange={e => setPassword(e.target.value)}
            onKeyDown={e => { if (e.key === "Enter") void handleSubmit(); }}
          />
        </div>

        {error && <p className="mt-3 text-xs text-wallet-clay">{error}</p>}

        <button
          onClick={() => void handleSubmit()}
          disabled={busy || !email || !password || (mode === "register" && !name)}
          className="mono-label mt-5 w-full rounded-full bg-wallet-ink py-3 text-sm text-wallet-paper disabled:opacity-40 hover:bg-wallet-clay transition-colors"
        >
          {busy ? "Please wait..." : mode === "login" ? "Sign in" : "Create account"}
        </button>

        <p className="mt-4 text-center text-xs text-wallet-muted">
          {mode === "login" ? "No account?" : "Already have an account?"}{" "}
          <button
            className="font-medium text-wallet-ink hover:underline"
            onClick={() => { setMode(m => m === "login" ? "register" : "login"); setError(null); }}
          >
            {mode === "login" ? "Register" : "Sign in"}
          </button>
        </p>
      </div>
    </div>
  );
}
