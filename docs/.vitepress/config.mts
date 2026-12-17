import { defineConfig } from 'vitepress'
import { withMermaid } from 'vitepress-plugin-mermaid'

// On GitHub Actions the site is served from https://<owner>.github.io/<repo>/.
// Locally (and for any custom domain) it is served from the root.
const repoName = process.env.GITHUB_REPOSITORY?.split('/')[1]
const base = process.env.DOCS_BASE ?? (repoName ? `/${repoName}/` : '/')

const repoUrl = 'https://github.com/Faseeu/traceline'

export default withMermaid(
  defineConfig({
    title: 'Traceline',
    lang: 'en-US',
    description:
      'Evidence-first graph investigation — follow the route, review the evidence.',
    base,
    cleanUrls: true,
    lastUpdated: true,
    appearance: 'dark',
    head: [
      ['link', { rel: 'icon', type: 'image/svg+xml', href: `${base}logo.svg` }],
      ['meta', { name: 'theme-color', content: '#0b1014' }],
      [
        'meta',
        { property: 'og:title', content: 'Traceline — evidence-first graph investigation' },
      ],
      [
        'meta',
        {
          property: 'og:description',
          content:
            'Follow the route, review the evidence. A small graph investigation prototype with deterministic path search.',
        },
      ],
    ],
    sitemap: {
      hostname:
        process.env.DOCS_HOSTNAME ?? 'https://faseeu.github.io/traceline/',
    },
    themeConfig: {
      logo: '/logo.svg',
      siteTitle: 'Traceline',
      nav: [
        { text: 'Guide', link: '/guide/what-is-traceline', activeMatch: '/guide/' },
        {
          text: 'Architecture',
          link: '/architecture/',
          activeMatch: '/architecture/',
        },
        {
          text: 'Reference',
          link: '/reference/engine',
          activeMatch: '/reference/',
        },
      ],
      sidebar: {
        '/guide/': [
          {
            text: 'Start here',
            items: [
              { text: 'What is Traceline?', link: '/guide/what-is-traceline' },
              { text: 'Getting started', link: '/guide/getting-started' },
            ],
          },
          {
            text: 'Using Traceline',
            items: [
              { text: 'The demo case', link: '/guide/demo-case' },
              { text: 'How it works', link: '/guide/how-it-works' },
              { text: 'Evidence and limits', link: '/guide/evidence-and-limits' },
            ],
          },
        ],
        '/architecture/': [
          {
            text: 'Architecture',
            items: [
              { text: 'System overview', link: '/architecture/' },
              { text: 'Graph model and storage', link: '/architecture/graph-model' },
              { text: 'Search and anchoring', link: '/architecture/search' },
              { text: 'Dashboard', link: '/architecture/dashboard' },
            ],
          },
        ],
        '/reference/': [
          {
            text: 'Reference',
            items: [
              { text: 'TracelineEngine API', link: '/reference/engine' },
              { text: 'Data schemas', link: '/reference/schemas' },
              { text: 'Configuration', link: '/reference/configuration' },
              { text: 'Project layout and checks', link: '/reference/project-layout' },
              { text: 'Deploying the docs', link: '/reference/deployment' },
            ],
          },
        ],
      },
      socialLinks: [{ icon: 'github', link: repoUrl }],
      editLink: {
        pattern: `${repoUrl}/edit/main/docs/:path`,
        text: 'Edit this page on GitHub',
      },
      search: {
        provider: 'local',
        options: {
          translations: {
            button: {
              buttonText: 'Search the docs',
              buttonAriaLabel: 'Search the docs',
            },
          },
        },
      },
      outline: { level: [2, 3], label: 'On this page' },
      docFooter: { prev: 'Previous', next: 'Next' },
      lastUpdated: {
        text: 'Last updated',
        formatOptions: { dateStyle: 'medium' },
      },
      footer: {
        message:
          'Traceline is a research prototype. The bundled Crosscurrent case is fictional training data.',
        copyright: 'MIT licensed. Built with VitePress.',
      },
    },
    markdown: {
      theme: { light: 'github-light', dark: 'github-dark' },
      lineNumbers: false,
    },
    mermaid: {
      theme: 'base',
      themeVariables: {
        fontFamily: 'ui-sans-serif, system-ui, sans-serif',
        primaryColor: '#123a3a',
        primaryTextColor: '#e6fffb',
        primaryBorderColor: '#2dd4bf',
        lineColor: '#5eead4',
        secondaryColor: '#1e293b',
        tertiaryColor: '#111827',
        tertiaryTextColor: '#dbe6ea',
        clusterBkg: '#0f172a',
        clusterBorder: '#334155',
        edgeLabelBackground: '#111827',
        actorBkg: '#123a3a',
        actorTextColor: '#e6fffb',
        actorBorder: '#2dd4bf',
        signalColor: '#94a3b8',
        signalTextColor: '#cbd5e1',
        noteBkgColor: '#1e293b',
        noteTextColor: '#e2e8f0',
        noteBorderColor: '#475569',
        activationBkgColor: '#134e4a',
        activationBorderColor: '#2dd4bf',
      },
      flowchart: { curve: 'basis', padding: 12 },
      sequence: { useMaxWidth: true },
    },
    vite: {
      server: {
        // The Arena preview proxy reaches the dev server through a dynamic host.
        allowedHosts: true,
        watch: {
          // Build output lives under docs/, so keep it out of the dev watcher.
          ignored: ['**/.vitepress/dist/**', '**/.vitepress/cache/**'],
        },
      },
    },
  })
)
