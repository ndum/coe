// Numbers the parts and their chapters in the navigation, such as «2 Netzwerk und Compute» and
// «2.1 VPC und Subnetze», so a reference to chapter 1.4 is easy to find. The page
// titles keep their wording. Only chapters carry a number: the assignment keeps its title «Auftrag 2»,
// which already names its part, and gets a badge, the competence grid is no chapter and stays
// unnumbered, as do the groups without a part.
import { defineRouteMiddleware } from '@astrojs/starlight/route-data';

const PARTS = ['start', 'basics', 'network', 'storage', 'scaling', 'iac', 'containers', 'operations'];

// The badge of an assignment in the sidebar, in the language of the page
const HAND_IN = { de: 'Abgabe', en: 'Hand-in' };

/** Number of the part a link belongs to, or -1 */
function partOf(href) {
  const folder = href.split('/').filter(Boolean).find((segment) => PARTS.includes(segment));
  return folder === undefined ? -1 : PARTS.indexOf(folder);
}

export const onRequest = defineRouteMiddleware((context) => {
  const route = context.locals.starlightRoute;
  const numbered = new Map();
  for (const group of route.sidebar) {
    if (group.type !== 'group') continue;
    let part = -1;
    let chapter = 0;
    for (const link of group.entries) {
      if (link.type !== 'link') continue;
      const number = partOf(link.href);
      if (number < 0) continue;
      part = number;
      // The assignment names its part in its own title, the competence grid is no chapter either
      if (link.href.endsWith('/assignment/')) {
        link.badge = { text: HAND_IN[route.lang.startsWith('en') ? 'en' : 'de'], variant: 'tip' };
        continue;
      }
      if (link.href.endsWith('/competences/')) continue;
      chapter += 1;
      link.label = `${part}.${chapter} ${link.label}`;
      numbered.set(link.href, link.label);
    }
    if (part >= 0) group.label = `${part} ${group.label}`;
  }
  // The links to the previous and the next page show the same numbers
  for (const key of ['prev', 'next']) {
    const link = route.pagination[key];
    if (link && numbered.has(link.href)) link.label = numbered.get(link.href);
  }
});
