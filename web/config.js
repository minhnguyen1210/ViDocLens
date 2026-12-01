// Deployment setting (ADR-P6-001): the public HTTPS address of the PC API (Tailscale Funnel),
// e.g. "https://<machine>.<tailnet>.ts.net". Empty means "same origin" for local testing.
// `?api=` in the page URL overrides it only on localhost, for development.
window.VIDOCLENS_CONFIG = {
  apiBase: "",
  readyPollSeconds: 30,
  galleryUrl: "gallery/gallery.json",
};
