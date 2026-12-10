/**
 * Tailwind configuration — AyuCare AI
 *
 * THEME ARCHITECTURE (centralised, do not scatter hardcoded colors):
 *
 * The sage scale, the ayurveda *tints* (50–300, i.e. surface tints) and the
 * three dosha colors are declared as `rgb(var(--…) / <alpha-value>)` so every
 * existing class name (text-sage-600, bg-ayurveda-50, border-dosha-vata/20 …)
 * automatically re-points at the right value per theme. The actual values live
 * in exactly one place: `:root` (light) and `.dark` (dark) in src/index.css.
 *
 * In dark mode the sage ramp INVERTS (50 becomes the page background, 900
 * becomes near-white text) which is why no `dark:` variants are needed for
 * sage classes. The ayurveda tints become dark brown surfaces so light text on
 * them keeps its contrast, and the dosha colors lighten so they stay legible
 * on dark cards.
 *
 * ayurveda 400–950 (the brand orange ramp used for buttons, gradients and
 * accents) and the neutral `white` stay literal hex values on purpose:
 * - white must remain #ffffff so opacity modifiers (bg-white/15,
 *   border-white/30) and `text-white` on brand gradients keep working;
 * - the orange ramp is dark enough for white text in both themes and is the
 *   brand identity, so it does not invert.
 *
 * `card` is the only additional semantic surface token: bg-white was replaced
 * with bg-card across the app so panels flip from white to dark in dark mode.
 */
/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Semantic surface: white in light, #1d1f18 in dark (see index.css).
        card: 'rgb(var(--c-card) / <alpha-value>)',
        // Ink that sits ON a saturated brand/dosha color: white in light,
        // near-black in dark (the dosha hues lighten in dark mode, so white
        // icons/text on them would drop to ~2:1).
        on: 'rgb(var(--c-on) / <alpha-value>)',
        ayurveda: {
          50: 'rgb(var(--ayurveda-50) / <alpha-value>)',
          100: 'rgb(var(--ayurveda-100) / <alpha-value>)',
          200: 'rgb(var(--ayurveda-200) / <alpha-value>)',
          300: 'rgb(var(--ayurveda-300) / <alpha-value>)',
          // Static brand ramp (dark enough for white text in both themes):
          400: '#f19745',
          500: '#d96413',
          600: '#c85110',
          700: '#b94413',
          800: '#943716',
          900: '#773014',
          950: '#401408',
        },
        dosha: {
          vata: 'rgb(var(--dosha-vata) / <alpha-value>)',
          pitta: 'rgb(var(--dosha-pitta) / <alpha-value>)',
          kapha: 'rgb(var(--dosha-kapha) / <alpha-value>)',
        },
        sage: {
          50: 'rgb(var(--sage-50) / <alpha-value>)',
          100: 'rgb(var(--sage-100) / <alpha-value>)',
          200: 'rgb(var(--sage-200) / <alpha-value>)',
          300: 'rgb(var(--sage-300) / <alpha-value>)',
          400: 'rgb(var(--sage-400) / <alpha-value>)',
          500: 'rgb(var(--sage-500) / <alpha-value>)',
          600: 'rgb(var(--sage-600) / <alpha-value>)',
          700: 'rgb(var(--sage-700) / <alpha-value>)',
          800: 'rgb(var(--sage-800) / <alpha-value>)',
          900: 'rgb(var(--sage-900) / <alpha-value>)',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        display: ['Plus Jakarta Sans', 'system-ui', 'sans-serif'],
        devanagari: ['Noto Sans Devanagari', 'sans-serif'],
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-up': 'slideUp 0.4s ease-out',
        'pulse-soft': 'pulseSoft 2s infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        pulseSoft: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.7' },
        },
      },
    },
  },
  plugins: [],
}