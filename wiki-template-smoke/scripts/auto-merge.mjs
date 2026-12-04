import {execFileSync} from 'node:child_process'
import {canAutoMerge} from './policy.mjs'
import config from '../wiki.config.json' with {type:'json'}
const gh = (...args) => JSON.parse(execFileSync('gh',args,{encoding:'utf8'}))
const event = JSON.parse(process.env.EVENT_JSON)
const run = event.workflow_run
if (config.automation.mode !== 'auto' || run.conclusion !== 'success' || run.event !== 'pull_request') process.exit(0)
const repo=process.env.GITHUB_REPOSITORY
const pulls=gh('api','--paginate',`repos/${repo}/pulls?state=open&per_page=100`, '--slurp').flat()
const candidates=pulls.filter(p => p.head.sha === run.head_sha && p.base.ref === process.env.DEFAULT_BRANCH)
if (candidates.length !== 1) { console.log('找不到唯一匹配当前提交的开放 PR，跳过。'); process.exit(0) }
const summary=candidates[0]
const linked = run.pull_requests || []
if (linked.length !== 1 || linked[0].number !== summary.number || linked[0].base?.ref !== process.env.DEFAULT_BRANCH) { console.log('无法将检查结果唯一绑定到目标 PR 和默认分支，跳过自动合并。'); process.exit(0) }
const pr=gh('api',`repos/${repo}/pulls/${summary.number}`)
if (pr.state !== 'open' || pr.head.sha !== run.head_sha || pr.base.ref !== process.env.DEFAULT_BRANCH) { console.log('PR 状态已变化，跳过。'); process.exit(0) }
const files=gh('api','--paginate',`repos/${repo}/pulls/${pr.number}/files?per_page=100`,'--slurp').flat()
if (files.length !== pr.changed_files || files.length >= 3000) { console.error('变更文件列表不完整，停止自动合并'); process.exit(1) }
const prefix='wiki-template-smoke/'
if (files.some(f => !f.filename.startsWith(prefix))) { console.log('测试范围外文件，跳过。'); process.exit(0) }
const reason=canAutoMerge(config,{author:pr.user.login},files.map(f => ({...f,filename:f.filename.slice(prefix.length)})))
if (reason) {console.log(`PR #${pr.number}: ${reason}`); process.exit(0)}
// Direct merge with a compare-and-swap SHA ensures the exact checked commit is merged.
// Branch protection, including required checks and approvals, remains enforced.
try {
  const result=gh('api','--method','PUT',`repos/${repo}/pulls/${pr.number}/merge`,'-f',`sha=${run.head_sha}`,'-f','merge_method=squash')
  console.log(`PR #${pr.number}: ${result.message}`)
  if (!result.merged) throw new Error('GitHub 未确认合并')
  // A workflow_dispatch created with GITHUB_TOKEN starts a new workflow run.
  // An ordinary push created by that token does not trigger another workflow.
  try {
    execFileSync('gh',['api','--method','POST',`repos/${repo}/actions/workflows/wiki-template-integration-deploy.yml/dispatches`,'-f',`ref=${process.env.DEFAULT_BRANCH}`],{stdio:'inherit'})
    console.log('已请求发布默认分支。')
  } catch (e) {
    console.error('合并已完成，但发布请求失败；请在 Actions 中手动运行 Deploy Wiki。')
    throw e
  }
} catch (e) { console.error(`PR #${pr.number} 未自动合并：请检查分支保护、权限、冲突和必需检查。`,e.message); process.exitCode=1 }
