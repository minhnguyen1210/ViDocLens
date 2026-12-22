// Deployment setting (ADR-P6-001): the public HTTPS address of the PC API (Tailscale Funnel),
// without a trailing slash. It is not a secret; the API checks the access code itself.
// For local testing open the page on localhost with `?api=http://127.0.0.1:8080`; the
// override works only on localhost. An empty value means "same origin".
window.VIDOCLENS_CONFIG = {
  apiBase: "https://vidoclens.tailc14637.ts.net",
  readyPollSeconds: 30,
  galleryUrl: "gallery/gallery.json",
};
