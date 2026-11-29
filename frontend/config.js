// KootTog Frontend Runtime Configuration
// When running locally on localhost/127.0.0.1, uses relative paths ('') to communicate with local backend.
// In production (e.g. deployed on Vercel), points to the live Render backend URL.
// [ACTION REQUIRED AFTER RENDER DEPLOYMENT]: Replace the URL below with your actual Render service URL.
window.API_BASE_URL = (
  window.location.hostname === 'localhost' ||
  window.location.hostname === '127.0.0.1'
) ? '' : 'https://koottog-backend.onrender.com';
