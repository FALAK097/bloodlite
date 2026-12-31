// Minimal Cloudflare edge proxy: serves the GitHub-connected Pages deployment
// on the custom domain without adding APIs, storage, analytics or data access.
export default {
  async fetch(request) {
    const target = new URL(request.url);
    target.protocol = 'https:';
    target.hostname = 'bloodlite.pages.dev';
    const headers = new Headers(request.headers);
    headers.delete('host');
    return fetch(target.toString(), {
      method: request.method,
      headers,
      body: ['GET', 'HEAD'].includes(request.method) ? undefined : request.body,
      redirect: 'manual',
    });
  },
};
