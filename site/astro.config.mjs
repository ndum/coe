// @ts-check
import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { unified } from '@astrojs/markdown-remark';
import starlight from '@astrojs/starlight';
import { defineConfig } from 'astro/config';
import remarkDirective from 'remark-directive';

import remarkContentLint from './src/plugins/remark-content-lint.mjs';
import remarkInlineFigures from './src/plugins/remark-inline-figures.mjs';
import remarkLearnBlocks from './src/plugins/remark-learn-blocks.mjs';

/** The repository root, so pages can embed tested files from apps/, checks/, tools/, templates/ and examples/. */
const repoRoot = fileURLToPath(new URL('..', import.meta.url));
const docs = new URL('./src/content/docs/', import.meta.url);

/** The parts in their order, then the project and the reference pages, src/route-data.js numbers the parts from 0 */
const PARTS = [
  { directory: 'start', label: 'Start', en: 'Getting started' },
  { directory: 'basics', label: 'Grundlagen', en: 'Fundamentals' },
  { directory: 'network', label: 'Netzwerk und Compute', en: 'Network and compute' },
  { directory: 'storage', label: 'Speicher und Datenbanken', en: 'Storage and databases' },
  { directory: 'scaling', label: 'Skalierung und Verfügbarkeit', en: 'Scaling and availability' },
  { directory: 'iac', label: 'Infrastruktur als Code', en: 'Infrastructure as code' },
  { directory: 'containers', label: 'Container und Serverless', en: 'Containers and serverless' },
  { directory: 'operations', label: 'Betrieb', en: 'Operations' },
  // The project and the reference pages close the sidebar without a number, src/route-data.js does not count them as a part
  { directory: 'project', label: 'Bewertung und Projekt', en: 'Assessment and project' },
  { directory: 'reference', label: 'Nachschlagen', en: 'Reference' },
];

// While the course is being written, the sidebar shows only the parts that already have pages
const sidebar = PARTS.filter(({ directory }) => existsSync(new URL(`${directory}/`, docs))).map(({ directory, label, en }) => ({
  label,
  translations: { en },
  collapsed: true,
  items: [{ autogenerate: { directory } }],
}));

export default defineConfig({
  // GitHub Pages of the repository, under github.io until the own domain follows
  site: 'https://ndum.github.io',
  // The site lives under /coe/, pull request previews are built under a path of their own
  base: process.env.SITE_BASE ?? '/coe/',
  trailingSlash: 'always',

  markdown: {
    processor: unified({
      gfm: true,
      // Smartypants would turn quotes into English curly quotes, wrong for Swiss German
      smartypants: false,
      remarkPlugins: [remarkDirective, remarkContentLint, [remarkLearnBlocks, { root: repoRoot }], remarkInlineFigures],
    }),
  },

  integrations: [
    starlight({
      title: 'HFI - Cloud of Everything (CoE)',
      description: 'Cloud of Everything mit AWS, ein zweisprachiges Praktikum für die höhere Fachschule.',
      defaultLocale: 'root',
      locales: {
        root: { label: 'Deutsch', lang: 'de-CH' },
        en: { label: 'English', lang: 'en' },
      },
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/ndum/coe' }],
      sidebar,
      disable404Route: true,
      // Numbers of parts and chapters in the navigation
      routeMiddleware: './src/route-data.js',
      customCss: ['./src/styles/course.css'],
      components: {
        Head: './src/components/Head.astro',
        Pagination: './src/components/Pagination.astro',
        Footer: './src/components/Footer.astro',
        // The field «Dein Kürzel» comes before the theme select, in the header and in the mobile menu
        ThemeSelect: './src/components/ThemeSelect.astro',
      },
    }),
  ],
});
