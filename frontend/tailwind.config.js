/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#fff9f6",
          100: "#fce8f0",
          200: "#ffd0e4",
          300: "#ff99cb",
          400: "#f464a7",
          500: "#e60071", // primary teal
          600: "#bc005a",
          700: "#922450",
          800: "#752042",
          900: "#55283f",
          950: "#321a29",
        },
        accent: {
          50: "#ecfaf3",
          500: "#4d8464", // emerald green
          600: "#385e49",
        }
      },
    },
  },
  plugins: [],
};
