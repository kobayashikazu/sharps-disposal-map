/**
 * Cloudflare Pages Middleware — Old Domain Sales-Safe Noindex Patch
 * Target: sharps-disposal-map.webmaster-kazu.com
 *
 * Behavior:
 *  - Keeps ALL pages 100% readable (200 OK) for human visitors & B2B/B2C email recipients.
 *  - Appends `X-Robots-Tag: noindex, nofollow` to EVERY response (static HTML, Edge SSR /:city/,
 *    /business/, /research/, /sitemap.xml, /feed.xml, JSON) so Google drops the old host cleanly
 *    without blocking crawlers or creating duplicate-content conflicts with us-sharps-locator.pages.dev.
 *  - Does NOT 301-redirect to the new host (prevents carrying over domain-level suppression).
 *  - Preserves internal 301 consolidation for the two retired pharmacy guides.
 */

const INTERNAL_301_REDIRECTS = {
  "/guides/cvs-sharps-disposal-policy": "/guides/does-cvs-walgreens-accept-used-needles/",
  "/guides/cvs-sharps-disposal-policy/": "/guides/does-cvs-walgreens-accept-used-needles/",
  "/guides/walgreens-sharps-disposal-policy": "/guides/does-cvs-walgreens-accept-used-needles/",
  "/guides/walgreens-sharps-disposal-policy/": "/guides/does-cvs-walgreens-accept-used-needles/",
};

export async function onRequest(context) {
  const url = new URL(context.request.url);
  const lowerPath = url.pathname.toLowerCase();

  if (Object.prototype.hasOwnProperty.call(INTERNAL_301_REDIRECTS, lowerPath)) {
    return Response.redirect(`${url.origin}${INTERNAL_301_REDIRECTS[lowerPath]}`, 301);
  }

  const res = await context.next();
  const headers = new Headers(res.headers);
  headers.set("X-Robots-Tag", "noindex, nofollow");

  return new Response(res.body, {
    status: res.status,
    statusText: res.statusText,
    headers,
  });
}
