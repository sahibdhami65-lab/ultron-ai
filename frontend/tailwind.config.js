/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ultron: {
          bg: "#08090C",
          panel: "#11141B",
          accent: "#FF263F",
          secondary: "#A61029",
          text: "#F4F5F8",
          muted: "#8B93A5",
          success: "#30C98B",
          warning: "#E9B44C",
          error: "#FF5268",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};
