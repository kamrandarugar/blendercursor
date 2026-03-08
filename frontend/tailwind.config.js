/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        // Blender-inspired dark palette
        surface: {
          0: "#0d0d0f",
          1: "#141416",
          2: "#1a1a1d",
          3: "#212124",
          4: "#2a2a2e",
          5: "#333337",
        },
        accent: {
          blue: "#4d9fff",
          orange: "#ff7733",
          green: "#44cc88",
          purple: "#9966ff",
          yellow: "#ffcc44",
          red: "#ff4444",
        },
        node: {
          geometry: "#4a90e2",
          math: "#e2914a",
          field: "#9b4ae2",
          output: "#4ae29b",
          input: "#e2e24a",
        },
      },
      fontFamily: {
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      animation: {
        "fade-in": "fadeIn 0.2s ease-out",
        "slide-up": "slideUp 0.3s ease-out",
        "pulse-soft": "pulseSoft 2s ease-in-out infinite",
        "node-enter": "nodeEnter 0.4s cubic-bezier(0.34, 1.56, 0.64, 1)",
        shimmer: "shimmer 1.5s infinite",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        pulseSoft: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.5" },
        },
        nodeEnter: {
          "0%": { opacity: "0", transform: "scale(0.8) translateY(-10px)" },
          "100%": { opacity: "1", transform: "scale(1) translateY(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
      },
    },
  },
  plugins: [],
};
