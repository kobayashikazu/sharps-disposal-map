/**
 * Cloudflare Pages Middleware:
 *  1) Enforces canonical HTTPS host (redirects *.pages.dev & http:// -> canonical SITE_ORIGIN)
 *  2) Executes consolidated guide 301 redirects ahead of static assets
 */

const CANONICAL_HOST = "sharps-disposal-map.webmaster-kazu.com";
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

  if (!isLocal && (host.endsWith(".pages.dev") || url.protocol === "http:")) {
    const dest = new URL(url.pathname + url.search, CANONICAL_ORIGIN);
    return Response.redirect(dest.toString(), 301);
  }

  const lowerPath = url.pathname.toLowerCase();
  if (Object.prototype.hasOwnProperty.call(EXACT_301_REDIRECTS, lowerPath)) {
    const targetOrigin = isLocal ? url.origin : CANONICAL_ORIGIN;
    return Response.redirect(`${targetOrigin}${EXACT_301_REDIRECTS[lowerPath]}`, 301);
  }

  return context.next();
}
