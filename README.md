# 飞书连接本机 Codex

这是整理后的完整工程版。所有文件名、导入路径和职责是一一对应的。

## 目录结构

```text
feishu_codex_bot_clean/
├── main.py
├── app/
│   └── config.py
├── channels/
│   └── feishu.py
├── codex/
│   ├── client.py
│   ├── models.py
│   └── parser.py
├── sessions/
│   ├── models.py
│   ├── repository.py
│   └── service.py
├── services/
│   ├── chat_service.py
│   └── command_service.py
├── handlers/
│   └── message_handler.py
├── utils/
│   ├── dedup.py
│   └── text.py
├── tests/
│   ├── test_codex_parser.py
│   └── test_session_service.py
├── data/
├── .env.example
├── requirements.txt
└── start.ps1
```

## 调用链

```text
main.py
  ↓ 创建各组件
channels/feishu.py
  ↓ 收到飞书事件
handlers/message_handler.py
  ├─ 命令 → services/command_service.py
  └─ 对话 → services/chat_service.py
                ├─ sessions/service.py
                └─ codex/client.py
                       └─ codex/parser.py
```

## 会话行为

当前飞书聊天默认绑定“默认会话”。

第一次普通消息执行：

```powershell
codex --ask-for-approval never --cd <workspace> exec --json --sandbox read-only -
```

程序读取 `thread.started.thread_id` 并保存到：

```text
data/codex_sessions.json
```

后续消息执行：

```powershell
codex --ask-for-approval never --cd <workspace> exec --json --sandbox read-only resume <SESSION_ID> -
```

只有收到会话命令时才切换。

## 飞书命令

```text
/current
/sessions
/new 项目A
/switch 项目A
/bind SESSION_ID 历史项目
/status
/help
```

## 启动

```powershell
Copy-Item .env.example .env
notepad .env
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

`start.ps1` 会：

1. 创建虚拟环境；
2. 安装依赖；
3. 运行单元测试；
4. 启动飞书长连接。

## 飞书开放平台配置

1. 创建企业自建应用。
2. 开启机器人。
3. 使用 WebSocket 长连接接收事件。
4. 订阅 `im.message.receive_v1`。
5. 添加单聊或群聊接收消息权限。
6. 添加 `im:message:send_as_bot`。
7. 发布并安装应用。

## Codex 本机检查

```powershell
codex --version
codex login status
where codex

cd D:\project\your_project
git init
codex exec --json "回复测试成功"
codex exec resume --last "刚才回复了什么"
```

## 权限

初次使用：

```dotenv
CODEX_SANDBOX=read-only
```

确认机器人只对可信用户开放并且项目已经提交 Git 后，再使用：

```dotenv
CODEX_SANDBOX=workspace-write
```

不要在普通电脑上使用 `danger-full-access`。
