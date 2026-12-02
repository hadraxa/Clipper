import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#14161a",
        panel: "#1c1f25",
        line: "#2b2f38",
        accent: "#f2b134",
      },
    },
  },
  plugins: [],
};
export default config;