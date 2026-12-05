// 构建五语言站点：zh_cn 落在产物根，其他语言落在同名子目录。
// 与 .github/workflows/pages.yml 里的构建步骤保持同一套参数。
import { spawnSync } from 'node:child_process'

const LANGS = ['zh_cn', 'zh_tw', 'en_us', 'ja_jp', 'ko_kr']
const ROOT = process.cwd()

for (const lang of LANGS) {
  const base = lang === 'zh_cn' ? '/hsr-knowledge-base/' : `/hsr-knowledge-base/${lang}/`
  const args = [
    'wiki/build_site.py',
    '--lang', lang,
    '--build',
    '--base', base,
    '--out-root', 'wiki/_site',
  ]
  console.log(`[build_all] ${lang} (base=${base})`)
  const r = spawnSync('python', args, { cwd: ROOT, stdio: 'inherit' })
  if (r.status !== 0) {
    console.error(`[build_all] ${lang} 构建失败，退出码 ${r.status}`)
    process.exit(r.status ?? 1)
  }
}
console.log('[build_all] 五语言构建完成')
