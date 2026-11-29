
import preset, { content } from 'frappe-ui/tailwind'
import colors from 'tailwindcss/colors'

// A brand colour is a CSS variable from src/index.css. Tailwind cannot add opacity (border-primary/12) to a bare
// var() and silently leaves such classes out, so the colour is mixed with transparent by the opacity it is given.
const brand = (variable) => `color-mix(in srgb, var(${variable}) calc(<alpha-value> * 100%), transparent)`

export default {
  presets: [preset],
  content: [
    ...content,
    './index.html',
    './src/**/*.{vue,js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        primary: brand('--color-primary'),
        'primary-soft': brand('--color-primary-soft'),
        accent: brand('--color-accent'),
        'accent-soft': brand('--color-accent-soft'),
        page: brand('--color-page'),

        // Restore the palette used by existing portal screens.
        red: colors.red,
        stone: colors.stone,
        emerald: colors.emerald,
        amber: colors.amber,
      },

      // Steps the mockup uses that Tailwind 3's opacity scale lacks. Without them border-primary/8 is left out.
      // src/brandOpacity.test.ts fails when a screen uses a step that is not here.
      opacity: {
        6: '0.06',
        7: '0.07',
        8: '0.08',
        12: '0.12',
        35: '0.35',
        45: '0.45',
        55: '0.55',
        65: '0.65',
      },

      fontFamily: {
        sans: ['Manrope', 'Avenir Next', 'Segoe UI', 'sans-serif'],
      },

      // Backwards compatibility with the portal's original Tailwind classes.
      borderRadius: {
        DEFAULT: '8px',
        sm: '4px',
        md: '10px',
        lg: '12px',
        xl: '16px',
        '2xl': '20px',
        '3xl': '24px',
      },

      boxShadow: {
        inner: 'inset 0 2px 4px 0 rgb(0 0 0 / 0.05)',
      },
    },
  },
}
