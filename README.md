# GitPulse

GitPulse 为你的 GitHub 主页生成一张每天更新的动画 SVG。

![GitPulse 示例，左侧是贡献趋势，右侧是活动分布，下方是每日贡献热力图](./ylv01-contribution-report.svg)

左边的折线显示最近几周的贡献变化，下方的热力图能帮你找到最活跃的那几天。右边的圆环则把提交代码、创建议题、审查代码等活动分开统计。

在个人主页仓库里加一个工作流，再给 README 加一行图片链接。以后 GitHub Actions 每天重新出图，电脑关机也能更新。

只想做一张年终回顾，可以直接用[本地预览](#本地预览)，选好日期，导出 SVG 或 PNG。

## 把图放到主页

假设你的用户名是 `octocat`，下面两处改动都在 **`octocat/octocat`** 这个仓库里完成。无需 fork GitPulse，也不用申请个人访问令牌。

### 1. 添加工作流

在默认分支新建 [`.github/workflows/gitpulse.yml`](./examples/gitpulse.yml)，粘贴下面的内容。

```yaml
name: GitPulse
on:
  schedule:
    - cron: '17 2 * * *'
  workflow_dispatch:

permissions:
  contents: write

concurrency: gitpulse-report

jobs:
  report:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: ylv01/gitpulse-contribution-visualizer@main
        with:
          publish: 'true'
```

### 2. 先跑一次

打开仓库的 **Actions → GitPulse → Run workflow**，选择默认分支运行。成功后，切换到新建的 `gitpulse-output` 分支，就能看到 `gitpulse.svg`。

工作流使用 GitHub 自动签发的 [`GITHUB_TOKEN`](https://docs.github.com/en/actions/tutorials/authenticate-with-github_token)。`contents: write` 允许它把图片提交到当前仓库。GitPulse 只更新输出分支上的这一个文件，内容相同时跳过提交。

示例中的 `@main` 会跟随 GitPulse 的最新代码。如果想固定版本，可以把 `main` 换成你审核过的完整提交 SHA。

### 3. 在 README 里引用

回到默认分支，把下面这行放进 `README.md`。记得把两处 `octocat` 都换成你的用户名。

```markdown
![我的 GitHub 贡献趋势](https://raw.githubusercontent.com/octocat/octocat/gitpulse-output/gitpulse.svg)
```

示例设在每天 UTC 02:17 运行，也就是北京时间和新加坡时间 10:17。打开主页时，浏览器会播放 SVG 里的动画。当天新增加的贡献要等下一次出图才会显示，图片地址始终不变。

## 调整图表

默认情况下，折线图显示最近 **5 周**的贡献，热力图保留最近 **180 天**的每日记录，右侧圆环统计账号创建以来的活动。

把工作流里的 `with` 部分换成下面这段，就能看到最近 12 个月的月度趋势，圆环和热力图则一起看最近 180 天。

```yaml
        with:
          publish: 'true'
          aggregation: month
          trend-periods: '12'
          heatmap-days: '180'
          activity-scope: selected
```

| 参数 | 默认值 | 用途 |
| --- | --- | --- |
| `username` | 当前仓库所有者 | 要查询的 GitHub 用户名 |
| `aggregation` | `week` | 折线图按天 `day`、周 `week` 或月 `month` 汇总 |
| `trend-periods` | `5` | 折线图显示几个周期，包含正在进行的这一期 |
| `heatmap-days` | `180` | 热力图显示多少天，含运行当天，按 UTC 计算 |
| `activity-scope` | `all` | `all` 统计全部历史，`selected` 跟随热力图日期 |
| `publish` | `'false'` | 设为 `'true'` 才会把 SVG 提交到 `gitpulse-output` |

如果你已有自己的发布流程，可以省略 `publish`，给 GitPulse 步骤加上 `id: pulse`，在同一个任务的后续步骤里用 `${{ steps.pulse.outputs.svg }}` 取得文件路径。此时只需 `contents: read`。

### 怎么读这张图

- **折线图**按 GitHub 贡献日历的计数汇总。每周从周一算起。如果今天是周二，最右边的点只包含周一和周二。拿它与前一整周比较时，记得留意这一点。
- **热力图**每格代表一天。一次推送可能包含多次提交，格子里的贡献数和 `git push` 的次数没有一一对应关系。
- **圆环**统计提交、拉取请求、议题、代码审查和创建仓库五类活动。创建仓库按发生次数计。圆环与热力图覆盖的日期、活动类别可能不同，因此两边的合计也可能不同。

数据来自 [GitHub GraphQL API](https://docs.github.com/en/graphql/reference/objects#contributionscollection)。私有贡献的可见范围受账号设置和令牌权限影响，因此云端生成的报告可能和你用个人令牌在本地生成的报告有差异。

## 本地预览

在项目根目录运行下面的命令，然后打开 [localhost:3000](http://localhost:3000)。

```sh
docker compose up --build
```

选择「单次生成」，输入用户名和 GitHub 个人访问令牌，选好日期，点击「生成图谱」。可以分别设置趋势图和热力图的日期范围，也可以指定固定的起止日期。动画用 SVG，静态图片用 PNG，想自己分析数据就导出 CSV。

单次生成时，页面输入的令牌只用于这次请求。使用 Docker Compose 时，也可以在根目录的 `.env` 中设置 `GITHUB_TOKEN`，让后端代为读取。请勿将令牌提交到仓库。

<details>
<summary>不用 Docker，在本机开发</summary>

准备 Python 3.12 和 Node.js 22。Windows 可以在项目根目录运行 `.\start-dev.ps1`，也可以打开两个终端分别启动服务。

**后端**使用 FastAPI 和 pandas。在根目录执行以下命令。

```sh
cd backend
python -m venv .venv
# Windows PowerShell 用 .\.venv\Scripts\Activate.ps1 激活环境
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

**前端**使用 Next.js 和 ECharts。在另一个终端从根目录启动。

```sh
cd frontend
npm ci
npm run dev
```

在 [API 文档](http://localhost:8000/docs) 里可以试用 `POST /api/contributions` 和 `POST /api/reports/svg`。后端在 `backend` 目录运行 `python -m pytest -q`，前端在 `frontend` 目录运行 `npm run typecheck` 和 `npm run build`。

</details>

<details>
<summary>继续使用 Windows 计划任务</summary>

需要推送到另一个仓库、指定分支或自定义图片路径时，可以继续用本机自动更新。这个模式需要电脑开机并能访问 GitHub。

1. 在本机启动前后端，切换到「自动更新」。填写目标仓库、分支、SVG 路径和具备目标仓库内容写入权限的令牌。
2. 选择「仅生成测试」，检查 `automation/generated/` 中的图片。确认目标后可以选择「立即推送」。
3. 勾选「启用每日任务」，保存配置，在项目根目录执行下面的命令。

```powershell
.\automation\register-task.ps1
```

本机自动化会把令牌保存在 `automation/.env.local`，把其他设置写入 `automation/config.local.json`。这两个文件都已被 Git 忽略。请只在受信任的本机环境使用自动化接口。

如果已迁到 GitHub Actions，确认新图片正常显示后，可以停用 Windows 任务 `GitPulse Daily Contribution Report`，避免两边重复更新。

</details>

## 常见问题

**Actions 成功了，主页为什么还显示旧图？** 先打开输出分支的 `gitpulse.svg`。如果文件已更新，检查 README 地址里的用户名、分支和文件名。地址正确时，可能还需要等图片缓存刷新。

**运行时报 403 怎么办？** 如果失败的是发布步骤，检查工作流是否有 `contents: write`，以及仓库规则是否允许 GitHub Actions 写入 `gitpulse-output`。

**为什么没有准点更新？** GitHub 繁忙时会推迟定时任务。公开仓库连续 60 天没有活动时，GitHub 还会自动停用定时工作流。可以从 Actions 页面重新启用，详见 [GitHub 定时触发说明](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)。

## 许可

[MIT](./LICENSE) © 2026 楊亮
