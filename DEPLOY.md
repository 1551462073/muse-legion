# 飞书桥接代码与部署（muse001 试点版）

## 架构
Thomas 飞书发消息 → 机器人长连接 → bridge.py 落盘 archive.jsonl + inbox 队列
→ hook 每 10 秒轮询唤醒 Muse → 处理（按 chat_id 隔离上下文）
→ reply.py 加「收到」表情 + 引用回复
每小时 cron：backup.sh 本地备份 + sync_doc.py 同步沟通记录与共享记忆到云文档/知识库

## 代码文件
- common.py：凭证加载、tenant token、API 调用（带重试，唯一入口）
- bridge.py：长连接收消息，write-ahead 落盘、去重、群 @ 剥离
- reply.py：表情确认 + 引用回复；send.py：普通文本
- sync_doc.py：每小时同步到飞书文档（退出码 2 = 缺权限）
- run.sh：守护进程（单实例锁、自动重启）；backup.sh：打包备份不含密钥，保留 14 份
- 数据：archive.jsonl / inbox/ / seen_ids.txt / SHARED_MEMORY.md / sync_state.json / backups/
- 凭证：.env（chmod 600），绝不进代码、备份、文档

## 部署步骤（每个 Muse 账号一份）
1. 飞书开放平台建企业自建应用，命名 muse00X，启用机器人能力
2. 批量导入权限（见下），事件订阅选长连接，添加 im.message.receive_v1
3. 发布版本，可用范围包含 Thomas；机器人加入指挥群
4. 账号环境里放 feishu-bridge 目录，.env 填该应用 App ID/Secret
5. python3 -m venv venv && venv/bin/pip install lark-oapi
6. setsid bash run.sh & 启动守护
7. 建 hook：每 10 秒轮询 inbox + 看门狗拉起桥接；建 cron：每小时备份+同步
8. 机器人加为知识库 museai 成员，共享记忆以知识库文档为准

## 权限清单（应用身份）
- im:message / im:message:send_as_bot：收发消息
- im:message.group_at_msg:readonly：群里 @ 机器人
- im:message.p2p_msg:readonly：单聊消息
- im:chat:readonly / im:resource：会话信息、图片文件
- docx:document：创建/读写云文档
- docs:permission.member:create：把文档共享给 Thomas
- wiki:wiki：读写知识库 museai

## 容灾
- 进程死：守护 2 秒重启 + hook 看门狗
- 处理中崩：inbox 未删自动重处理，去重防重复
- 账号不可用：知识库文档恢复共享记忆与沟通记录
- 详见 RECOVERY.md
