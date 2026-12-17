/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', '"Noto Sans Telugu"', '"Noto Sans Devanagari"', "system-ui", "sans-serif"]
      },
      colors: {
        surface: "#FAF9F6",
        navy: "#0F172A",
        tealAccent: "#0D9488"
      }
    }
  },
  plugins: []
};
