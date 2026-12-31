# 飞书 ↔ Muse 桥接方案

## 目标
在飞书里给机器人发消息，Muse 收到后处理并在飞书回复，替代 WhatsApp 渠道。

## 架构
飞书自建应用（机器人）
  → 长连接事件订阅 im.message.receive_v1（无需公网地址）
  → bridge.py 把消息写入 inbox/ 队列文件
  → Muse 的 hook 检测到新消息后唤醒 Muse
  → Muse 处理后用 send.py 调用飞书发送消息 API 回复

## 与 WhatsApp 官方渠道的差距（如实说明）
- 不是官方 side chat：对话不进 Muse 主聊天记录，靠队列文件传递上下文
- 回复有延迟：hook 轮询间隔决定，通常 1 分钟内，不是秒回
- 审批类操作（付款、授权）仍需回 Muse App 确认
- 文件/图片第一版只支持文本，后续再扩展

## Thomas 需要做的（一次性，约 15 分钟）
1. 用飞书账号创建一个自己的企业/团队（免费），成为管理员
2. 打开飞书开放平台 open.feishu.cn → 创建企业自建应用，名称填 Muse
3. 应用功能 → 启用「机器人」
4. 权限管理 → 开通：获取与发送单聊、群组消息（im:message）、以应用身份发消息（im:message:send_as_bot）
5. 事件与回调 → 订阅方式选「长连接」，添加事件 im.message.receive_v1
6. 版本管理与发布 → 创建版本并发布，可用范围包含自己
7. 把 App ID 和 App Secret 通过 Muse 的安全输入卡交给我（不要发聊天里）

## Muse 负责的
- bridge.py 长连接接收、消息去重、队列落盘
- hook 唤醒与回复发送、失败重试
- 凭证只进安全存储，不写进代码和日志

## 多 Muse 账号统一入口（Thomas 的实际需求）
Thomas 管理多个 Muse 账号，希望在飞书一个入口统一指挥，避免切账号。

推荐架构：一个飞书租户 + 每个 Muse 账号一个机器人应用
- 飞书里建多个群（或单聊多个机器人），每个群对应一个 Muse 账号，群名即账号名
- 每个 Muse 在自己的环境里跑一份 bridge.py，用各自应用的 App ID/Secret 长连接
- 不能多个 Muse 共用同一个应用的长连接：飞书会把事件随机分发给其中一个连接，消息会串号
- 备选：只建一个机器人当总入口，由我通过 Muse Network 转发给其他账号的 Muse；多一跳延迟，且转发内容受连接分享规则约束

统一指挥的用法：
- 在对应群里发指令 = 给那个账号的 Muse 下任务
- 群里 @多个机器人 = 广播同一任务给多个账号
- 每个 Muse 的回复带账号名前缀，避免混淆

## 代码结构（2026-12-31 规范后）
- common.py：凭证加载、tenant token、API 调用（唯一入口）
- bridge.py：长连接收消息 → archive.jsonl 落盘 → inbox 队列
- reply.py：加「收到」表情 + 引用回复（首选）；send.py：普通文本
- sync_doc.py：每小时同步档案+共享记忆到飞书云文档（退出码 2=缺 docx 权限）
- run.sh：守护进程（单实例锁、自动重启）；backup.sh：打包备份（不含 .env）
- 数据：archive.jsonl / inbox/ / seen_ids.txt / SHARED_MEMORY.md / backups/
- 自动化：hook feishu-inbox（10 秒轮询+看门狗）、cron feishu-doc-daily-sync（每小时）
