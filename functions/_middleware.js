/**
 * Cloudflare Pages Middleware (us-sharps-locator.pages.dev):
 *  1) Enforces HTTPS on canonical host (http:// -> https:// 301)
 *  2) Executes consolidated guide 301 redirects ahead of static assets
 *  3) Adds `X-Robots-Tag: noindex, nofollow` on Cloudflare preview deployment
 *     subdomains (`<hash>.us-sharps-locator.pages.dev`) to prevent preview duplication
 *     WITHOUT redirecting the canonical `us-sharps-locator.pages.dev` host!
 */

const CANONICAL_HOST = "us-sharps-locator.pages.dev";
const CANONICAL_ORIGIN = `https://${CANONICAL_HOST}`;

const EXACT_301_REDIRECTS = {
  "/guides/cvs-sharps-disposal-policy": "/guides/does-cvs-walgreens-accept-used-needles/",
  "/guides/cvs-sharps-disposal-policy/": "/guides/does-cvs-walgreens-accept-used-needles/",
  "/guides/walgreens-sharps-disposal-policy": "/guides/does-cvs-walgreens-accept-used-needles/",
  "/guides/walgreens-sharps-disposal-policy/": "/guides/does-cvs-walgreens-accept-used-needles/",
};

export async function onRequest(context) {
  const url = new URL(context.request.url);
  const host = url.hostname.toLowerCase();
  const isLocal = host === "localhost" || host === "127.0.0.1";
  const isPreviewHost = !isLocal && host !== CANONICAL_HOST && host.endsWith(".pages.dev");

  // 1) Force HTTPS on production host
  if (!isLocal && url.protocol === "http:") {
    const dest = new URL(url.pathname + url.search, CANONICAL_ORIGIN);
    return Response.redirect(dest.toString(), 301);
  }

  // 2) Consolidated guide 301 redirects (takes precedence over static assets)
  const lowerPath = url.pathname.toLowerCase();
  if (Object.prototype.hasOwnProperty.call(EXACT_301_REDIRECTS, lowerPath)) {
    const targetOrigin = isLocal || isPreviewHost ? url.origin : CANONICAL_ORIGIN;
    return Response.redirect(`${targetOrigin}${EXACT_301_REDIRECTS[lowerPath]}`, 301);
  }

  const res = await context.next();

  // 3) Prevent indexing of hash-prefixed Cloudflare preview deployments
  if (isPreviewHost) {
    const headers = new Headers(res.headers);
    headers.set("X-Robots-Tag", "noindex, nofollow");
    return new Response(res.body, { status: res.status, statusText: res.statusText, headers });
  }

  return res;
}
