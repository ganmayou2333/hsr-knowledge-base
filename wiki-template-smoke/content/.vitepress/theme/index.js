import DefaultTheme from 'vitepress/theme'
import './style.css'
export default {...DefaultTheme, enhanceApp({app}) { if (typeof document !== 'undefined') document.documentElement.style.setProperty('--wiki-accent', __WIKI_ACCENT__) }}
