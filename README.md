# clawd-watch

每 5 分钟看一眼 `https://claude.dev/terminal/swag-status.json`，
Clawd 毛绒（或者贴纸、新周边）一开放就用 ntfy 推送到手机。

- 推送频道写在 `.github/workflows/watch.yml` 的 `NTFY_TOPIC` 里，手机上的 ntfy App 订阅这个名字就能收到。
- 测试推送：Actions → clawd-watch → Run workflow，勾选 "Send a test push"。
- `state.json` 是上一次看到的状态，只有状态变了才会提醒、才会提交。
- GitHub 的定时任务高峰时会晚几分钟；仓库 60 天没有提交，定时任务会被自动停掉（GitHub 会先发邮件），到时候在 Actions 页面点一下重新启用就行。
