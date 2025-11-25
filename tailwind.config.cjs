const defaultTheme = require("tailwindcss/defaultTheme");
const forms = require("@tailwindcss/forms");
const typography = require("@tailwindcss/typography");

module.exports = {
  darkMode: "class",
  content: [
    "./templates/**/*.{html,htm}",
    "./steelquote/**/*.{py,html}",
    "./static/js/**/*.js"
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          primary: {
            DEFAULT: "#1d4ed8",
            foreground: "#f8fafc"
          },
          secondary: {
            DEFAULT: "#0ea5e9",
            foreground: "#f0f9ff"
          }
        }
      },
      fontFamily: {
        sans: ["Inter", ...defaultTheme.fontFamily.sans]
      },
      container: {
        center: true,
        padding: {
          DEFAULT: "1rem",
          lg: "2rem"
        }
      }
    }
  },
  plugins: [
    forms({
      strategy: "class"
    }),
    typography,
    function ({ addVariant }) {
      addVariant("rtl", '[dir="rtl"] &');
      addVariant("ltr", '[dir="ltr"] &');
    }
  ]
};
