import type { Config } from 'tailwindcss'

const config: Config = {
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        background: 'var(--background)',
        foreground: 'var(--foreground)',
        // Design system
        void: '#0a0a0f',
        surface: '#0f0f1a',
        'surface-2': '#15151f',
        'surface-3': '#1c1c2e',
        border: '#2a2a3d',
        'border-bright': '#3d3d5c',
        accent: '#6366f1',
        'accent-dim': '#4f46e5',
        'accent-bright': '#818cf8',
        'accent-glow': 'rgba(99, 102, 241, 0.15)',
        success: '#22c55e',
        'success-dim': '#166534',
        warning: '#f59e0b',
        danger: '#ef4444',
        'danger-dim': '#7f1d1d',
        muted: '#6b7280',
        subtle: '#374151',
        text: '#e2e8f0',
        'text-dim': '#94a3b8',
        'text-bright': '#f8fafc',
        // Severity
        severity_high: '#ef4444',
        severity_medium: '#f59e0b',
        severity_low: '#22c55e',
        // Stages
        stage_active: '#6366f1',
        stage_done: '#22c55e',
        stage_pending: '#374151',
        stage_error: '#ef4444',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      backgroundImage: {
        'grid-pattern': 'radial-gradient(rgba(99, 102, 241, 0.08) 1px, transparent 1px)',
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'gradient-conic': 'conic-gradient(from 180deg at 50% 50%, var(--tw-gradient-stops))',
        'hero-gradient': 'linear-gradient(135deg, #0a0a0f 0%, #0f0f1a 50%, #130a1f 100%)',
        'card-gradient': 'linear-gradient(135deg, rgba(99, 102, 241, 0.05) 0%, rgba(15, 15, 26, 0) 100%)',
        'accent-gradient': 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)',
      },
      backgroundSize: {
        'grid': '24px 24px',
      },
      boxShadow: {
        'glow-accent': '0 0 20px rgba(99, 102, 241, 0.3)',
        'glow-sm': '0 0 10px rgba(99, 102, 241, 0.15)',
        'card': '0 4px 24px rgba(0, 0, 0, 0.4)',
        'card-hover': '0 8px 40px rgba(0, 0, 0, 0.5)',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'spin-slow': 'spin 3s linear infinite',
        'slide-up': 'slideUp 0.3s ease-out',
        'fade-in': 'fadeIn 0.4s ease-out',
        'shimmer': 'shimmer 2s linear infinite',
        'ping-slow': 'ping 2s cubic-bezier(0, 0, 0.2, 1) infinite',
      },
      keyframes: {
        slideUp: {
          '0%': { transform: 'translateY(10px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
      },
    },
  },
  plugins: [],
}
export default config
