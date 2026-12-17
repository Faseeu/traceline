---
title: Deploying the docs
description: Publish the VitePress site to GitHub Pages and configure the base path.
---

# Deploying the docs

The documentation is a static VitePress site. This page describes a GitHub Pages
deployment; any static host works the same way.

## Build locally

```sh
npm ci
npm run docs:build
```

Output is written to `docs/.vitepress/dist`. Preview the production build with:

```sh
npm run docs:preview
```

## Base path

VitePress needs to know the path the site is served from.

| Deployment | Base path |
| --- | --- |
| Project page, `https://<owner>.github.io/<repo>/` | `/<repo>/` |
| User/organisation page or custom domain | `/` |

The build derives `/<repo>/` automatically from `GITHUB_REPOSITORY` in CI and uses `/`
locally. Set `DOCS_BASE` to override either behavior:

```sh
DOCS_BASE=/traceline/ npm run docs:build
```

`DOCS_HOSTNAME` overrides the sitemap hostname (defaults to the project Pages URL).

## GitHub Actions workflow

Enable **Settings → Pages → Build and deployment → Source: GitHub Actions**, then add
`.github/workflows/docs.yml`:

```yaml
name: Deploy documentation

on:
  push:
    branches: [main]
    paths:
      - 'docs/**'
      - 'package.json'
      - 'package-lock.json'
      - '.github/workflows/docs.yml'
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: true

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: npm
      - run: npm ci
      - run: npm run docs:build
      - uses: actions/configure-pages@v5
      - uses: actions/upload-pages-artifact@v3
        with:
          path: docs/.vitepress/dist

  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - name: Deploy to GitHub Pages
        id: deployment
        uses: actions/deploy-pages@v4
```

`npm ci` requires the committed `package-lock.json`. The build fails on broken internal
links, so a documentation-only change still gets a useful check.

::: tip Repository settings
Adding a workflow file requires a token with `workflows` permission. If you cannot push
it from your tooling, create the file through the GitHub web UI or grant that permission
to the integration.
:::

## Custom domain

1. Set `DOCS_BASE=/` for the build (or remove the automatic repository prefix).
2. Add the domain under **Settings → Pages → Custom domain**.
3. Set `DOCS_HOSTNAME=https://your.domain/` so the sitemap uses it.

## Related

- [Configuration](./configuration) — environment variables and docs commands.
- [Project layout and checks](./project-layout)
