import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}"
  ],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        sans: [
          "\"Noto Sans Kannada\"",
          "\"Noto Sans Devanagari\"",
          "\"Nirmala UI\"",
          "system-ui",
          "sans-serif"
        ]
      },
      colors: {
        sunlight: {
          bg: "#FFFDF5",
          card: "#FFFFFF",
          border: "#1F2937",
          text: "#111827",
          muted: "#374151"
        },
        farm: {
          green: "#15803D",
          greenLight: "#DCFCE7",
          red: "#B91C1C",
          redLight: "#FEE2E2",
          amber: "#B45309",
          amberLight: "#FEF3C7",
          blue: "#1D4ED8",
          blueLight: "#DBEAFE"
        }
      }
    }
  },
  plugins: []
};

export default config;
