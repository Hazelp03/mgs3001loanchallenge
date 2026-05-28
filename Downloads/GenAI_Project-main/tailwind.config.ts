import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./features/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        shell: {
          bg: "oklch(var(--shell-bg) / <alpha-value>)",
          surface: "oklch(var(--shell-surface) / <alpha-value>)",
          border: "oklch(var(--shell-border) / <alpha-value>)",
          text: "oklch(var(--shell-text) / <alpha-value>)",
          muted: "oklch(var(--shell-muted) / <alpha-value>)",
          accent: "oklch(var(--shell-accent) / <alpha-value>)",
          accentSoft: "oklch(var(--shell-accent-soft) / <alpha-value>)",
        },
        wallet: {
          paper: "oklch(var(--wallet-paper) / <alpha-value>)",
          surface: "oklch(var(--wallet-surface) / <alpha-value>)",
          ticket: "oklch(var(--wallet-ticket) / <alpha-value>)",
          clay: "oklch(var(--wallet-clay) / <alpha-value>)",
          receipt: "oklch(var(--wallet-receipt) / <alpha-value>)",
          ink: "oklch(var(--wallet-ink) / <alpha-value>)",
          line: "oklch(var(--wallet-line) / <alpha-value>)",
          muted: "oklch(var(--wallet-muted) / <alpha-value>)",
          soft: "oklch(var(--wallet-soft) / <alpha-value>)",
        },
      },
      boxShadow: {
        shell: "0 18px 45px -32px oklch(var(--shell-shadow) / 0.5)",
        wallet: "0 26px 70px -48px oklch(var(--wallet-shadow) / 0.72)",
      },
    },
  },
  plugins: [],
};

export default config;
