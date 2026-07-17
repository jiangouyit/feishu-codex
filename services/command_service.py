from app.config import Settings
from sessions.service import SessionService


class CommandService:
    """解析并执行飞书中的会话管理命令。"""

    def __init__(
        self,
        session_service: SessionService,
        settings: Settings,
    ) -> None:
        self._sessions = session_service
        self._settings = settings

    def handle(
        self,
        chat_id: str,
        text: str,
    ) -> str | None:
        command, _, argument = text.partition(" ")
        command = command.lower()
        argument = argument.strip()

        if command == "/help":
            return self._help_text()

        if command in {"/current", "/session"}:
            name, session = (
                self._sessions.get_active(chat_id)
            )
            return (
                "当前 Codex 会话\n\n"
                f"名称：{name}\n"
                "Session ID："
                f"{session.thread_id or '尚未初始化'}\n"
                f"工作目录：{session.workspace}"
            )

        if command in {"/sessions", "/list"}:
            active_name, sessions = (
                self._sessions.list_sessions(
                    chat_id
                )
            )
            lines = ["Codex 会话列表", ""]
            for session in sessions:
                marker = (
                    " ← 当前"
                    if session.name == active_name
                    else ""
                )
                short_id = (
                    session.thread_id[:12]
                    if session.thread_id
                    else "未初始化"
                )
                lines.append(
                    f"- {session.name}："
                    f"{short_id}{marker}"
                )
            return "\n".join(lines)

        if command == "/new":
            session = self._sessions.create(
                chat_id=chat_id,
                name=argument or None,
            )
            return (
                f"已新建并切换到：{session.name}\n"
                "发送下一条普通消息后，"
                "会创建并绑定新的 Codex Session。"
            )

        if command == "/switch":
            if not argument:
                raise ValueError(
                    "用法：/switch 会话名称"
                )
            session = self._sessions.switch(
                chat_id=chat_id,
                name=argument,
            )
            return (
                f"已切换到：{session.name}\n"
                "Session ID："
                f"{session.thread_id or '尚未初始化'}"
            )

        if command == "/bind":
            parts = argument.split(maxsplit=1)
            if not parts:
                raise ValueError(
                    "用法："
                    "/bind SESSION_ID [会话名称]"
                )

            thread_id = parts[0]
            name = (
                parts[1]
                if len(parts) == 2
                else None
            )
            session = (
                self._sessions.bind_existing(
                    chat_id=chat_id,
                    thread_id=thread_id,
                    name=name,
                )
            )
            return (
                f"已绑定并切换到："
                f"{session.name}\n"
                f"Session ID："
                f"{session.thread_id}"
            )

        if command == "/status":
            name, session = (
                self._sessions.get_active(chat_id)
            )
            return (
                "运行状态\n\n"
                f"当前会话：{name}\n"
                "Session ID："
                f"{session.thread_id or '尚未初始化'}\n"
                f"工作目录："
                f"{self._settings.codex_workspace}\n"
                f"沙箱："
                f"{self._settings.codex_sandbox}\n"
                f"Codex："
                f"{self._settings.codex_bin}"
            )

        if text.startswith("/"):
            raise ValueError(
                "未知命令。发送 /help 查看命令。"
            )

        return None

    @staticmethod
    def _help_text() -> str:
        return (
            "飞书 Codex 命令\n\n"
            "/current 查看当前会话\n"
            "/sessions 查看全部会话\n"
            "/new [名称] 新建并切换会话\n"
            "/switch 名称 切换已有会话\n"
            "/bind SESSION_ID [名称] "
            "绑定已有 Codex 会话\n"
            "/status 查看运行状态\n"
            "/help 查看帮助\n\n"
            "普通消息始终发送给当前会话。"
        )
