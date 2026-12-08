/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        ayurveda: {
          50: '#fef7ee',
          100: '#fdedd6',
          200: '#fad8ad',
          300: '#f6bc7a',
          400: '#f19745',
          500: '#ed781e',
          600: '#e05d14',
          700: '#b94413',
          800: '#943716',
          900: '#773014',
          950: '#401408',
        },
        dosha: {
          vata: '#6d28d9',
          pitta: '#dc2626',
          kapha: '#16a34a',
        },
        sage: {
          50: '#f6f7f4',
          100: '#ebece4',
          200: '#d7d9cb',
          300: '#bcc0a6',
          400: '#9aa27a',
          500: '#7f8660',
          600: '#656b4e',
          700: '#515440',
          800: '#444638',
          900: '#3c3d31',
        }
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