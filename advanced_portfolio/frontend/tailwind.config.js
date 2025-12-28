/** @type {import('tailwindcss').Config} */
module.exports = {
    content: [
        "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
        "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    ],
    darkMode: 'class', // Enable manual dark mode toggle
    theme: {
        extend: {
            colors: {
                // Neo-Fintech Palette
                background: '#0F172A', // Slate 900
                surface: '#1E293B',    // Slate 800
                primary: {
                    DEFAULT: '#3B82F6',  // Blue 500
                    dark: '#2563EB',     // Blue 600
                    light: '#60A5FA',    // Blue 400
                },
                accent: {
                    DEFAULT: '#10B981',  // Emerald 500 (Growth)
                    glow: '#34D399',     // Emerald 400
                },
                danger: '#EF4444',     // Red 500
            },
            fontFamily: {
                sans: ['var(--font-inter)', 'sans-serif'],
            },
            animation: {
                'fade-in': 'fadeIn 0.5s ease-out',
                'slide-up': 'slideUp 0.5s ease-out',
            },
            keyframes: {
                fadeIn: {
                    '0%': { opacity: '0' },
                    '100%': { opacity: '1' },
                },
                slideUp: {
                    '0%': { transform: 'translateY(20px)', opacity: '0' },
                    '100%': { transform: 'translateY(0)', opacity: '1' },
                },
            },
        },
    },
    plugins: [],
};
