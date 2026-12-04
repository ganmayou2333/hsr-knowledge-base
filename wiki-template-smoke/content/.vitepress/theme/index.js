import DefaultTheme from 'vitepress/theme'
import {h} from 'vue'
import settings from '../../../wiki.config.json' with {type: 'json'}
import './style.css'
export default {
  ...DefaultTheme,
  Layout: () => h(DefaultTheme.Layout, null, {
    'layout-bottom': () => settings.showCredit && settings.footer ? h('footer', {class:'wiki-credit'}, settings.footer) : null
  }),
  enhanceApp() { if (typeof document !== 'undefined') document.documentElement.style.setProperty('--wiki-accent', __WIKI_ACCENT__) }
}
