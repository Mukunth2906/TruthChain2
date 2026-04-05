/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        tcbg: '#0b0f1a',
        tcpanel: '#121828',
        tcborder: '#1f2a44',
        tcaccent: '#5eead4',
      },
    },
  },
  plugins: [],
}
