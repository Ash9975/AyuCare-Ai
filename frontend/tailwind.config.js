/**
 * Tailwind configuration — AyuCare AI
 *
 * THEME ARCHITECTURE (centralised, do not scatter hardcoded colors):
 *
 * Every colour scale is declared as `rgb(var(--…) / <alpha-value>)` so each
 * class name (text-sage-600, bg-ayurveda-50, border-dosha-vata/20 …)
 * automatically re-points at the right value per theme. The actual values live
 * in exactly one place: `:root` (light) and `.dark` (dark) in src/index.css.
 *
 * In dark mode the sage ramp INVERTS (50 becomes the page background, 900
 * becomes near-white text) which is why no `dark:` variants are needed for
 * sage classes. The ayurveda ramp inverts the same way (50/950 become the
 * tinted surfaces, 300/200 become the light accent text) and lands on the
 * premium charcoal + botanical-green palette specified for dark mode:
 *
 *   sidebar #171717 · page #212121 · card #2a2a2a · hover #333333 ·
 *   border #3a3a3a · text #f5f5f5 / #b4b4b4 / #858585 ·
 *   botanical green #7bae86 · teal #5bb8b0 · success #73b98a ·
 *   warning #e6b566 · error #e47777
 *
 * `red` / `amber` / `green` keep Tailwind's stock values in light mode: the
 * variable carries a fallback equal to the built-in hex, and only `.dark`
 * overrides it. `white` stays literal #ffffff on purpose so opacity modifiers
 * (bg-white/15, border-white/30) and `text-white` keep working.
 *
 * `card`, `on` and `sidebar` are the additional semantic surface tokens:
 * `bg-white` was replaced with `bg-card` across the app so panels flip from
 * white to charcoal in dark mode, and `bg-sidebar` gives the navigation rail
 * its own (#171717) value one step darker than the page.
 */
import defaultColors from 'tailwindcss/colors';

/** '12 34 56' — the space-separated RGB form every token in index.css uses. */
const rgb = (hex) =>
  hex
    .replace('#', '')
    .match(/../g)
    .map((channel) => parseInt(channel, 16))
    .join(' ');

/**
 * A stock Tailwind scale re-exposed as CSS variables. The fallback is the
 * built-in hex, so light mode is byte-for-byte the default palette unless
 * index.css deliberately overrides a step.
 */
const scale = (name) =>
  Object.fromEntries(
    [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950].map((step) => [
      step,
      `rgb(var(--${name}-${step}, ${rgb(defaultColors[name][step])}) / <alpha-value>)`,
    ]),
  );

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
        // Semantic surface: white in light, #2a2a2a in dark (see index.css).
        card: 'rgb(var(--c-card) / <alpha-value>)',
        // Navigation rail: same as the card in light, #171717 in dark so the
        // sidebar reads as a distinct layer next to the #212121 page.
        sidebar: 'rgb(var(--c-sidebar) / <alpha-value>)',
        // Ink that sits ON a saturated brand/dosha color: white in light,
        // near-black in dark (the accents lighten in dark mode, so white
        // icons/text on them would drop to ~2:1).
        on: 'rgb(var(--c-on) / <alpha-value>)',
        ayurveda: {
          50: 'rgb(var(--ayurveda-50) / <alpha-value>)',
          100: 'rgb(var(--ayurveda-100) / <alpha-value>)',
          200: 'rgb(var(--ayurveda-200) / <alpha-value>)',
          300: 'rgb(var(--ayurveda-300) / <alpha-value>)',
          400: 'rgb(var(--ayurveda-400) / <alpha-value>)',
          500: 'rgb(var(--ayurveda-500) / <alpha-value>)',
          600: 'rgb(var(--ayurveda-600) / <alpha-value>)',
          700: 'rgb(var(--ayurveda-700) / <alpha-value>)',
          800: 'rgb(var(--ayurveda-800) / <alpha-value>)',
          900: 'rgb(var(--ayurveda-900) / <alpha-value>)',
          950: 'rgb(var(--ayurveda-950) / <alpha-value>)',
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
        // Semantic status scales. Light keeps Tailwind's defaults through the
        // variable fallback; `.dark` re-points them at the muted
        // success/warning/error tones of the dark palette.
        red: scale('red'),
        amber: scale('amber'),
        green: scale('green'),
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
          '0%': { opacity: 0 },
          '100%': { opacity: 1 },
        },
        slideUp: {
          '0%': { opacity: 0, transform: 'translateY(10px)' },
          '100%': { opacity: 1, transform: 'translateY(0)' },
        },
        pulseSoft: {
          '0%, 100%': { opacity: 1 },
          '50%': { opacity: 0.7 },
        },
      },
    },
  },
  plugins: [],
};
