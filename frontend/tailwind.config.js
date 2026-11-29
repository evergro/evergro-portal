
import preset, { content } from 'frappe-ui/tailwind'
import { fontSize as frappeFontSize } from 'frappe-ui/tailwind/tokens'
import colors from 'tailwindcss/colors'

// A brand colour is a CSS variable from src/index.css. Tailwind cannot add opacity (border-primary/12) to a bare
// var() and silently leaves such classes out, so the colour is mixed with transparent by the opacity it is given.
// frappe-ui gives every text size a font weight (420). A responsive size such as md:text-xl then comes after
// font-black in the CSS and makes bold headings thin on bigger screens. The sizes keep everything but the weight,
// and the body sets 420 once (src/index.css), so text without a weight class looks the same as before.
const fontSize = Object.fromEntries(
  Object.entries(frappeFontSize).map(([key, { fontSize: size, fontWeight, ...meta }]) => [key, [size, meta]]),
)

const brand = (variable) => `color-mix(in srgb, var(${variable}) calc(<alpha-value> * 100%), transparent)`

export default {
  presets: [preset],
  content: [
    ...content,
    './index.html',
    './src/**/*.{vue,js,ts,jsx,tsx}',
  ],
  theme: {
    fontSize,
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
