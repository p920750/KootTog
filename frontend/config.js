// KootTog Frontend Runtime Configuration
// In local development, relative URLs ('') proxy directly to port 8080.
// In production on Vercel, points to the live Render backend URL.
const isLocal = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';

window.API_BASE_URL = isLocal ? '' : 'https://koottog-backend.onrender.com';
window.STORE_URL = isLocal ? 'http://localhost:5000' : 'https://koottog-backend.onrender.com/store/';

// Automatically update all storefront links on the page when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('a[href="http://localhost:5000"]').forEach(el => {
    el.href = window.STORE_URL;
  });
});
