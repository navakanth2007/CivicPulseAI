/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#effcfa',
          100: '#c9f5ee',
          200: '#94ebde',
          300: '#5eead4',
          400: '#2dd4bf',
          500: '#14b8a6',
          600: '#0f766e',
          700: '#0d5f59',
          800: '#0b4a46',
          900: '#083836',
          950: '#042220',
        },
        status: {
          critical: '#dc2626',
          high: '#ea580c',
          medium: '#d97706',
          low: '#6b7280',
          resolved: '#16a34a',
          progress: '#2563eb',
        },
      },
      fontFamily: {
        sans: [
          'Inter',
          'ui-sans-serif',
          'system-ui',
          '-apple-system',
          'Segoe UI',
          'Roboto',
          'sans-serif',
        ],
      },
      boxShadow: {
        soft: '0 2px 8px 0 rgb(15 118 110 / 0.06), 0 1px 2px 0 rgb(0 0 0 / 0.04)',
        card: '0 4px 16px -2px rgb(15 118 110 / 0.10), 0 2px 6px -2px rgb(0 0 0 / 0.06)',
      },
      borderRadius: {
        xl2: '1.25rem',
      },
      keyframes: {
        pulseSoft: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.55' },
        },
        fadeUp: {
          '0%': { opacity: '0', transform: 'translateY(6px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
      animation: {
        'pulse-soft': 'pulseSoft 2s ease-in-out infinite',
        'fade-up': 'fadeUp 0.4s ease-out',
      },
    },
  },
  plugins: [],
}
