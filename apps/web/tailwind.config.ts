import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: "#6B21A8",
        lavender: "#F3E8FF",
        sidebar: "#3B0764"
      }
    }
  },
  plugins: []
};

export default config;
