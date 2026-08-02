/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        sentinel: {
          50: "#eef7ff",
          500: "#0e7490",
          600: "#0c6178",
          900: "#0b2e3a",
        },
        danger: {
          low: "#2e7d32",
          medium: "#f9a825",
          high: "#ef6c00",
          critical: "#c62828",
        },
      },
    },
  },
  plugins: [],
}
