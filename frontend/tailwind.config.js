/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: [
    "./index.html",
    "./src/**/*.{ts,tsx,js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        apple: {
          blue:   '#007AFF',
          green:  '#34C759',
          red:    '#FF3B30',
          orange: '#FF9500',
          yellow: '#FFCC00',
          purple: '#AF52DE',
          indigo: '#5856D6',
          cyan:   '#5AC8FA',
        },
      },
      backdropBlur: {
        apple: '20px',
        'apple-strong': '40px',
      },
      animation: {
        'spring-in': 'springIn 0.35s cubic-bezier(0.34, 1.56, 0.64, 1)',
        'fade-up':   'fadeUp 0.3s ease-out',
        'shimmer':   'shimmer 2s linear infinite',
      },
      keyframes: {
        springIn: {
          '0%':   { opacity: '0', transform: 'scale(0.92) translateY(8px)' },
          '100%': { opacity: '1', transform: 'scale(1) translateY(0)' },
        },
        fadeUp: {
          '0%':   { opacity: '0', transform: 'translateY(12px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        shimmer: {
          '0%':   { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
      },
      borderRadius: {
        apple: '10px',
        'apple-lg': '16px',
        'apple-xl': '20px',
        'apple-2xl': '24px',
      },
    },
  },
  plugins: [],
}
