// Minimal Cloudflare edge proxy: serves the GitHub-connected Pages deployment
// on the custom domain without adding APIs, storage, analytics or data access.
// `no-transform` prevents the zone proxy from injecting Web Analytics beacons
// into the HTML payload (CSP already blocks them, this keeps the document clean).
export default {
  async fetch(request) {
    const target = new URL(request.url);
    target.protocol = 'https:';
    target.hostname = 'bloodlite.pages.dev';
    const headers = new Headers(request.headers);
    headers.delete('host');
    const response = await fetch(target.toString(), {
      method: request.method,
      headers,
      body: ['GET', 'HEAD'].includes(request.method) ? undefined : request.body,
      redirect: 'manual',
    });
    const out = new Headers(response.headers);
    if ((out.get('content-type') || '').includes('text/html')) {
      out.set('cache-control', 'public, no-transform');
    }
    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: out,
    });
  },
};
