import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Swarm Terminal Color System
        terminal: {
          bg: "#080B11",
          surface: "#0D1117",
          elevated: "#161B22",
          border: "#21262D",
          borderHover: "#30363D",
        },
        brand: {
          cyan: "#00D4FF",
          cyanDim: "#00A3C4",
          green: "#00FF88",
          greenDim: "#00C96D",
          red: "#FF4444",
          redDim: "#CC3333",
          yellow: "#FFD700",
          orange: "#FF8C00",
          purple: "#8B5CF6",
          pink: "#EC4899",
        },
        signal: {
          buy: "#00FF88",
          sell: "#FF4444",
          hold: "#FFD700",
          wait: "#8B5CF6",
        },
        risk: {
          low: "#00FF88",
          medium: "#FFD700",
          high: "#FF8C00",
          critical: "#FF4444",
        },
        text: {
          primary: "#E6EDF3",
          secondary: "#8B949E",
          muted: "#484F58",
          accent: "#00D4FF",
        },
      },
      fontFamily: {
        mono: ["'JetBrains Mono'", "'Fira Code'", "monospace"],
        sans: ["'Inter'", "sans-serif"],
      },
      backgroundImage: {
        "grid-pattern":
          "linear-gradient(rgba(0, 212, 255, 0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(0, 212, 255, 0.03) 1px, transparent 1px)",
        "glow-cyan": "radial-gradient(circle, rgba(0, 212, 255, 0.15) 0%, transparent 70%)",
        "glow-green": "radial-gradient(circle, rgba(0, 255, 136, 0.15) 0%, transparent 70%)",
      },
      backgroundSize: {
        "grid-size": "40px 40px",
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "glow": "glow 2s ease-in-out infinite alternate",
        "scan": "scan 3s linear infinite",
        "fade-in": "fadeIn 0.3s ease-in",
        "slide-up": "slideUp 0.4s ease-out",
      },
      keyframes: {
        glow: {
          "0%": { boxShadow: "0 0 5px rgba(0, 212, 255, 0.5)" },
          "100%": { boxShadow: "0 0 20px rgba(0, 212, 255, 0.8), 0 0 40px rgba(0, 212, 255, 0.3)" },
        },
        scan: {
          "0%": { transform: "translateY(-100%)" },
          "100%": { transform: "translateY(100%)" },
        },
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { transform: "translateY(10px)", opacity: "0" },
          "100%": { transform: "translateY(0)", opacity: "1" },
        },
      },
      boxShadow: {
        "glow-cyan": "0 0 20px rgba(0, 212, 255, 0.3)",
        "glow-green": "0 0 20px rgba(0, 255, 136, 0.3)",
        "glow-red": "0 0 20px rgba(255, 68, 68, 0.3)",
        "panel": "0 4px 24px rgba(0, 0, 0, 0.4)",
      },
    },
  },
  plugins: [],
};

export default config;
