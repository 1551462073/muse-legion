# 飞书桥接容灾与恢复手册

## 数据分层（任一层丢失可由其他层恢复）
1. 飞书云文档《Muse共享记忆与飞书沟通记录》：跨账号单一事实源，每日同步。账号全挂时数据仍在飞书。
2. 本地 archive.jsonl：沟通全量档案，写入即 fsync，处理前先落盘（write-ahead）。
3. SHARED_MEMORY.md + MEMORY.md：共享/本账号记忆。
4. backups/：每日打包（不含密钥），保留 14 份。

## 故障场景
- 桥接进程死：守护进程 2 秒重启 + hook 每 10 秒看门狗拉起。已验证。
- VM 重启/更换：home 目录持久化，文件不丢；进程需 hook 看门狗自动拉起（hook 随账号恢复）。
- Muse 账号不可用：其他账号读飞书云文档恢复共享记忆与沟通记录；本地档案随账号恢复后继续。
- 消息处理中途崩：inbox 文件未删，恢复后重新处理；seen_ids 防重复；回复可能重复一次，可接受。
- 飞书长连接断开期间的消息：飞书可能不重推，是最大丢失窗口。缓解：守护+看门狗把断开压到秒级；重要指令 Thomas 可在群里重发。

## 恢复步骤（新账号/新环境）
1. 复制 feishu-bridge 目录（或解压 backups 最新包），填 .env（该账号自己的 App ID/Secret）。
2. python3 -m venv venv && venv/bin/pip install lark-oapi
3. setsid bash run.sh & 启动守护。
4. 创建 feishu-inbox hook（10 秒轮询）与每日同步 cron，指令见十账号落地手册。
5. 从飞书云文档读回共享记忆，覆盖 SHARED_MEMORY.md 后继续。

## 已知缺口
- 云文档同步依赖 docx:document 权限，未开通前数据只有本地两份（档案+备份）。
- 已改为每小时同步，丢失窗口约 1 小时。
