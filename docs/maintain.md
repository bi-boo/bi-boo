# 维护说明

这个仓库是 GitHub 个人主页 `bi-boo/bi-boo` 的本地项目。

根目录 `README.md` 是生成结果，会显示在 GitHub 主页上。平时不要直接改 `README.md`，优先改 `data/projects.toml`。

## 本地更新

```bash
make build
```

脚本会读取 `data/projects.toml`，再通过 GitHub 公共 API 拉取仓库语言、Star 数、最近更新时间等公开数据，生成新的 `README.md`。

如果 GitHub API 限流，脚本会使用 `data/github-cache.json` 里的上次可用数据。也可以临时设置 `GITHUB_TOKEN` 提高额度。不要把 Token 写进仓库。

只想用本地缓存生成，不访问 GitHub：

```bash
make build-offline
```

## 校验

```bash
make compile
make test
make check
```

`make check` 默认用本地缓存确认当前 `README.md` 是否和脚本生成结果一致，不访问 GitHub。需要强制在线检查时使用：

```bash
make check-online
```

## 同步到 GitHub

后续把这个本地项目推到公开仓库 `bi-boo/bi-boo` 后，GitHub 会把根目录 `README.md` 展示到个人主页。

`docs/update-readme-workflow.example.yml` 是 GitHub Actions 自动更新示例。当前本机 `gh` 登录 Token 没有 `workflow` scope，不能直接推送 `.github/workflows/*.yml`。需要启用远端自动更新时，先用带 `workflow` scope 的 GitHub Token 重新登录，再把示例文件复制到 `.github/workflows/update-readme.yml`。

默认不自动推送。需要远程同步时，先检查：

```bash
git status
git remote -v
git log --oneline -5
```
