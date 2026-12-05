import DefaultTheme from 'vitepress/theme'
import {h} from 'vue'
import './style.css'

// 六禁（ADR-0015）：无圆角、无阴影、无渐变、无非图标图片、无外链脚本、无外链样式。
export default {
  ...DefaultTheme,
  enhanceApp({app}) {
    app.component('SiteHeader', {
      render() {
        return h(DefaultTheme.Layout, null, {
          'nav-bar-content-before': () => h('span', {class: 'site-mark'}, 'HSR 知识库'),
        })
      }
    })
  }
}
