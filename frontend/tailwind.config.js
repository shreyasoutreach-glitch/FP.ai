/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx,js,jsx}'],
  theme: {
    extend: {
      colors: {
        fp: {
          bg: '#F8F5EC',
          surface: '#FFFDF8',
          card: '#FFFFFF',
          border: '#E7E0D3',
          accent: '#142342',
          'accent-glow': '#263B63',
          critical: '#B42318',
          high: '#B54708',
          medium: '#946200',
          low: '#24734B',
          text: '#111827',
          muted: '#626B78',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'scan': 'scan 2s linear infinite',
        'fade-up': 'fadeUp 0.4s ease-out',
        'glow': 'glow 2s ease-in-out infinite alternate',
      },
      keyframes: {
        scan: {
          '0%': { transform: 'translateY(-100%)' },
          '100%': { transform: 'translateY(100vh)' },
        },
        fadeUp: {
          '0%': { opacity: '0', transform: 'translateY(16px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        glow: {
          '0%': { boxShadow: '0 0 5px rgba(154,185,154,0.12)' },
          '100%': { boxShadow: '0 0 18px rgba(154,185,154,0.24)' },
        }
      },
      backgroundImage: {
        'grid-pattern': 'linear-gradient(rgba(154,185,154,0.035) 1px, transparent 1px), linear-gradient(90deg, rgba(154,185,154,0.035) 1px, transparent 1px)',
      },
      backgroundSize: { 'grid': '40px 40px' },
    },
  },
  plugins: [require('@tailwindcss/typography')],
}
