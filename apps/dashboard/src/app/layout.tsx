import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SWARM TERMINAL | AI Market Intelligence",
  description: "Multi-agent AI market intelligence platform — probabilistic signals, paper trading, swarm consensus.",
  icons: { icon: "/favicon.ico" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="scanline-overlay terminal-grid min-h-screen antialiased">
        {children}
      </body>
    </html>
  );
}
