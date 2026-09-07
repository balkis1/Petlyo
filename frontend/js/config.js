// ── Petlyo API base URL ─────────────────────────────────────────────────────
// Shared by chat.js, features.js, bookings.js. Must load before those.
window.PETLYO_BACKEND = (window.Capacitor?.isNativePlatform?.())
  ? 'https://petlyo.vercel.app/api'
  : (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
    ? 'http://localhost:8000'
    : '/api';
