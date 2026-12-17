import { defineConfig } from "blume";

// The Arena preview proxy reaches the dev server through a dynamic hostname.
const allowPreviewHosts = {
  name: "traceline-allow-preview-hosts",
  hooks: {
    "astro:config:setup": ({ updateConfig }: { updateConfig: (config: unknown) => void }) =>
      updateConfig({ server: { allowedHosts: true } }),
  },
};

const isGitHubPages = process.env.GITHUB_ACTIONS === "true";

export default defineConfig({
  title: "Traceline",
  description:
    "Evidence-first graph investigation — follow the route, review the evidence.",
  logo: "/logo.svg",
  content: { root: "docs" },
  integrations: [allowPreviewHosts],
  theme: {
    accent: "teal",
    radius: "md",
    mode: "system",
    // Self-host from the @fontsource packages so builds never call Google Fonts.
    fonts: {
      display: {
        name: "Inter",
        variants: [
          { src: "./node_modules/@fontsource/inter/files/inter-latin-400-normal.woff2", weight: 400 },
          { src: "./node_modules/@fontsource/inter/files/inter-latin-500-normal.woff2", weight: 500 },
          { src: "./node_modules/@fontsource/inter/files/inter-latin-600-normal.woff2", weight: 600 },
          { src: "./node_modules/@fontsource/inter/files/inter-latin-700-normal.woff2", weight: 700 },
        ],
      },
      body: {
        name: "Inter",
        variants: [
          { src: "./node_modules/@fontsource/inter/files/inter-latin-400-normal.woff2", weight: 400 },
          { src: "./node_modules/@fontsource/inter/files/inter-latin-500-normal.woff2", weight: 500 },
          { src: "./node_modules/@fontsource/inter/files/inter-latin-600-normal.woff2", weight: 600 },
          { src: "./node_modules/@fontsource/inter/files/inter-latin-700-normal.woff2", weight: 700 },
        ],
      },
      mono: {
        name: "JetBrains Mono",
        variants: [
          { src: "./node_modules/@fontsource/jetbrains-mono/files/jetbrains-mono-latin-400-normal.woff2", weight: 400 },
          { src: "./node_modules/@fontsource/jetbrains-mono/files/jetbrains-mono-latin-600-normal.woff2", weight: 600 },
        ],
      },
    },
  },
  github: { owner: "Faseeu", repo: "traceline" },
  navigation: {
    actions: [{ href: "/project-guide", label: "Project guide" }],
  },
  export: { pdf: true, epub: true },
  lastModified: "git",
  deployment: {
    site: "https://faseeu.github.io",
    base: isGitHubPages ? "/traceline" : "/",
  },
});
