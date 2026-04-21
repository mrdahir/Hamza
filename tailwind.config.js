/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./journal/templates/**/*.html", "./templates/**/*.html"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        serif: ["Lora", "ui-serif", "Georgia", "serif"],
      },
      maxWidth: {
        measure: "75ch",
      },
    },
  },
  plugins: [require("@tailwindcss/typography")],
};
