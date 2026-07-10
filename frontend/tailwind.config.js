/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        darkBg: "#0F1012",       // Dark charcoal background
        darkCard: "rgba(28, 29, 32, 0.7)", // Deep grey cards
        primaryNeon: "#94A3B8",   // Silver-slate primary highlights
        secondaryNeon: "#4B5563", // Dark gray accents
        accentNeon: "#1F2937",    // Cool slate gray borders
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
}
