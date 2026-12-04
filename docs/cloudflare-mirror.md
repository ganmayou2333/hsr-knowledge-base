# Cloudflare 备用站

GitHub Pages 仍是主站。Cloudflare Workers Static Assets 可作为独立备用入口；这不提供自动域名故障切换。

1. 在 Cloudflare 账户确认 Worker `hsr-knowledge-base` 和目标账户，确保该 Worker 不承载其他服务。
2. 在 GitHub 仓库 Settings → Secrets and variables → Actions 添加 secrets：`CLOUDFLARE_API_TOKEN`（仅授予该账户 Workers 部署所需权限）和 `CLOUDFLARE_ACCOUNT_ID`。不要将令牌提交到仓库。
3. 在 Actions variables 新建 `WIKI_CLOUDFLARE_ENABLED`，值为 `true`。在 Actions 手动运行 `Mirror Wiki to Cloudflare`，确认部署记录及备用域名可用。
4. 若 Cloudflare 已启用 Git 集成自动构建，同一 Worker 应仅由一种部署方式管理，避免互相覆盖；请先核对后在 Cloudflare 设置中关闭重复自动构建。
5. 需要备用访问地址时，在 Cloudflare 的域和路由中配置 workers.dev 或自定义域名。部署失败不会阻止 GitHub Pages 的独立发布。

镜像工作流复用主站的固定 StarRailRes 版本及 Python 构建步骤，输出整个 `wiki` 目录。
