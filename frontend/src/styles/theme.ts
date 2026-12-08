/** Design System Theme Tokens */

export const colors = {
  // Primary - Ayurveda Terracotta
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

  // Dosha Colors
  dosha: {
    vata: '#6d28d9',
    pitta: '#dc2626',
    kapha: '#16a34a',
  },

  // Neutral - Sage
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
  },

  // Semantic
  success: '#16a34a',
  warning: '#f59e0b',
  error: '#dc2626',
  info: '#2563eb',

  // Background
  background: {
    primary: '#fefcf8',
    secondary: '#f6f7f4',
    tertiary: '#ebece4',
  },

  // Text
  text: {
    primary: '#3c3d31',
    secondary: '#656b4e',
    tertiary: '#9aa27a',
    inverse: '#fefcf8',
  },

  // Border
  border: {
    light: '#d7d9cb',
    medium: '#bcc0a6',
    dark: '#9aa27a',
  },
};

export const spacing = {
  0: '0',
  1: '0.25rem',   // 4px
  2: '0.5rem',    // 8px
  3: '0.75rem',   // 12px
  4: '1rem',      // 16px
  5: '1.25rem',   // 20px
  6: '1.5rem',    // 24px
  8: '2rem',      // 32px
  10: '2.5rem',   // 40px
  12: '3rem',     // 48px
  16: '4rem',     // 64px
  20: '5rem',     // 80px
  24: '6rem',     // 96px,
};

export const borderRadius = {
  none: '0',
  sm: '0.25rem',
  md: '0.375rem',
  lg: '0.5rem',
  xl: '0.75rem',
  '2xl': '1rem',
  full: '9999px',
};

export const typography = {
  fontFamily: {
    sans: ['Inter', 'system-ui', 'sans-serif'],
    display: ['Plus Jakarta Sans', 'system-ui', 'sans-serif'],
    devanagari: ['Noto Sans Devanagari', 'sans-serif'],
    mono: ['JetBrains Mono', 'monospace'],
  },
  fontSize: {
    xs: ['0.75rem', { lineHeight: '1rem' }],
    sm: ['0.875rem', { lineHeight: '1.25rem' }],
    base: ['1rem', { lineHeight: '1.5rem' }],
    lg: ['1.125rem', { lineHeight: '1.75rem' }],
    xl: ['1.25rem', { lineHeight: '1.75rem' }],
    '2xl': ['1.5rem', { lineHeight: '2rem' }],
    '3xl': ['1.875rem', { lineHeight: '2.25rem' }],
    '4xl': ['2.25rem', { lineHeight: '2.5rem' }],
    '5xl': ['3rem', { lineHeight: '1' }],
    '6xl': ['3.75rem', { lineHeight: '1' }],
  },
  fontWeight: {
    normal: '400',
    medium: '500',
    semibold: '600',
    bold: '700',
    extrabold: '800',
  },
};

export const shadows = {
  none: 'none',
  sm: '0 1px 2px 0 rgb(0 0 0 / 0.05)',
  md: '0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)',
  lg: '0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)',
  xl: '0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1)',
  inner: 'inset 0 2px 4px 0 rgb(0 0 0 / 0.05)',
};

export const transitions = {
  fast: '150ms ease-out',
  normal: '250ms ease-out',
  slow: '350ms ease-out',
};

export const breakpoints = {
  sm: '640px',
  md: '768px',
  lg: '1024px',
  xl: '1280px',
  '2xl': '1536px',
};

export const zIndex = {
  hide: -1,
  base: 0,
  dropdown: 1000,
  sticky: 1100,
  modal: 1300,
  popover: 1400,
  toast: 1500,
  tooltip: 1600,
};

export const theme = {
  colors,
  spacing,
  borderRadius,
  typography,
  shadows,
  transitions,
  breakpoints,
  zIndex,
};

export type Theme = typeof theme;