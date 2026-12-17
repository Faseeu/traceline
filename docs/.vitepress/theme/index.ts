import type { Theme } from 'vitepress'
import DefaultTheme from 'vitepress/theme'
import RouteExplorer from './components/RouteExplorer.vue'
import './custom.css'

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    app.component('RouteExplorer', RouteExplorer)
  },
} satisfies Theme
