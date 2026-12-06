import DefaultTheme from 'vitepress/theme'
import {h} from 'vue'
import './style.css'

// 六禁（ADR-0015）：无圆角、无阴影、无渐变、无非图标图片、无外链脚本、无外链样式。
// 图标以内联 SVG 呈现（不走 <img>），不引入外链资源。
//
// 槽位要挂在 Layout 上：主题对象里覆盖 Layout 并传入槽位，才会进到实际渲染；
// 覆盖 enhanceApp 注册的同名组件不会生效（VitePress 1.x 没有 SiteHeader 组件）。
const LOGO_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" aria-hidden="true">
  <path d="M3 3h13l5 5v13H3z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="miter"/>
  <path d="M16 3v5h5" stroke="currentColor" stroke-width="1.7" stroke-linejoin="miter"/>
  <path d="M6.5 9.5h11M6.5 13h11M6.5 16.5h11" stroke="currentColor" stroke-width="1.1" opacity=".45"/>
  <path d="M10 7v12" stroke="currentColor" stroke-width="1.1" opacity=".45"/>
  <rect x="8.2" y="11.2" width="3.6" height="3.6" fill="currentColor"/>
</svg>`

function logo() {
  return h('span', {class: 'site-logo', 'aria-hidden': 'true', innerHTML: LOGO_SVG})
}

export default {
  ...DefaultTheme,
  Layout: () => h(DefaultTheme.Layout, null, {
    'nav-bar-content-before': () => h('span', {class: 'site-mark'}, [logo(), 'HSR 知识库']),
    // 页脚：左侧站点自己的版权信息，右侧一行小字的 powered-by 署名
    // （与 MediaWiki 页脚「Powered by MediaWiki」同一形态）。
    'layout-bottom': () => h('footer', {class: 'site-footer'}, [
      h('div', {class: 'site-footer-info'}, [
        h('p', {class: 'site-footer-copyright'}, [
          '© 米哈游版权所有 · 本站为非官方、非商业同人整理，与 HoYoverse 无关联 · ',
          h('a', {class: 'site-footer-link', href: 'https://github.com/ganmayou2333/hsr-knowledge-base'}, 'hsr-knowledge-base'),
          ' · AGPL-3.0（仅覆盖代码与编排） · 图标来自 StarRailRes',
        ]),
      ]),
      h('p', {class: 'site-footer-powered'}, [
        logo(),
        h('span', null, [
          '本站内容由 ',
          h('a', {class: 'site-footer-link', href: 'https://github.com/ganmayou2333/wikiloom'}, '织识 Wikiloom'),
          ' 驱动',
        ]),
      ]),
    ]),
  }),
}
