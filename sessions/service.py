from datetime import datetime
from threading import RLock

from sessions.models import (
    ChatSessionState,
    SessionRecord,
)
from sessions.repository import JsonSessionRepository


class SessionService:
    """负责新建、切换、绑定和查询 Codex Session。"""

    def __init__(
        self,
        repository: JsonSessionRepository,
        default_workspace: str,
    ) -> None:
        self._repository = repository
        self._default_workspace = (
            default_workspace
        )
        self._lock = RLock()

        raw = repository.load()
        self._chats: dict[
            str,
            ChatSessionState,
        ] = {
            chat_id: ChatSessionState.from_dict(
                chat_data
            )
            for chat_id, chat_data
            in raw.get("chats", {}).items()
        }

    def get_active(
        self,
        chat_id: str,
    ) -> tuple[str, SessionRecord]:
        with self._lock:
            chat = self._ensure_chat(chat_id)
            session = chat.sessions[
                chat.active_name
            ]
            return chat.active_name, session

    def list_sessions(
        self,
        chat_id: str,
    ) -> tuple[str, list[SessionRecord]]:
        with self._lock:
            chat = self._ensure_chat(chat_id)
            return (
                chat.active_name,
                list(chat.sessions.values()),
            )

    def create(
        self,
        chat_id: str,
        name: str | None = None,
    ) -> SessionRecord:
        with self._lock:
            chat = self._ensure_chat(chat_id)
            final_name = self._validate_name(
                name or self._auto_name()
            )

            if final_name in chat.sessions:
                raise ValueError(
                    f"会话 `{final_name}` 已存在。"
                )

            now = self._now()
            session = SessionRecord(
                name=final_name,
                thread_id=None,
                workspace=self._default_workspace,
                created_at=now,
                updated_at=now,
            )
            chat.sessions[final_name] = session
            chat.active_name = final_name
            self._save()
            return session

    def switch(
        self,
        chat_id: str,
        name: str,
    ) -> SessionRecord:
        with self._lock:
            chat = self._ensure_chat(chat_id)
            final_name = self._validate_name(name)

            if final_name not in chat.sessions:
                raise ValueError(
                    f"会话 `{final_name}` 不存在。"
                )

            chat.active_name = final_name
            chat.sessions[
                final_name
            ].updated_at = self._now()
            self._save()
            return chat.sessions[final_name]

    def bind_current_thread(
        self,
        chat_id: str,
        thread_id: str,
    ) -> SessionRecord:
        with self._lock:
            chat = self._ensure_chat(chat_id)
            session = chat.sessions[
                chat.active_name
            ]
            session.thread_id = thread_id
            session.updated_at = self._now()
            self._save()
            return session

    def bind_existing(
        self,
        chat_id: str,
        thread_id: str,
        name: str | None = None,
    ) -> SessionRecord:
        thread_id = thread_id.strip()
        if not thread_id:
            raise ValueError(
                "Codex Session ID 不能为空。"
            )

        with self._lock:
            chat = self._ensure_chat(chat_id)
            final_name = self._validate_name(
                name or f"绑定-{thread_id[:8]}"
            )

            if final_name in chat.sessions:
                raise ValueError(
                    f"会话 `{final_name}` 已存在。"
                )

            now = self._now()
            session = SessionRecord(
                name=final_name,
                thread_id=thread_id,
                workspace=self._default_workspace,
                created_at=now,
                updated_at=now,
            )
            chat.sessions[final_name] = session
            chat.active_name = final_name
            self._save()
            return session

    def _ensure_chat(
        self,
        chat_id: str,
    ) -> ChatSessionState:
        if chat_id not in self._chats:
            now = self._now()
            default_session = SessionRecord(
                name="默认会话",
                thread_id=None,
                workspace=self._default_workspace,
                created_at=now,
                updated_at=now,
            )
            self._chats[chat_id] = ChatSessionState(
                active_name="默认会话",
                sessions={
                    "默认会话": default_session
                },
            )
            self._save()

        chat = self._chats[chat_id]

        if (
            chat.active_name
            not in chat.sessions
        ):
            chat.active_name = next(
                iter(chat.sessions)
            )
            self._save()

        return chat

    def _save(self) -> None:
        self._repository.save(
            {
                "version": 1,
                "chats": {
                    chat_id: chat.to_dict()
                    for chat_id, chat
                    in self._chats.items()
                },
            }
        )

    @staticmethod
    def _validate_name(name: str) -> str:
        value = name.strip()
        if not value:
            raise ValueError("会话名称不能为空。")
        if len(value) > 40:
            raise ValueError(
                "会话名称不能超过 40 个字符。"
            )
        if value.startswith("/"):
            raise ValueError(
                "会话名称不能以 `/` 开头。"
            )
        return value

    @staticmethod
    def _auto_name() -> str:
        return (
            "会话-"
            + datetime.now().strftime(
                "%m%d-%H%M%S"
            )
        )

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(
            timespec="seconds"
        )
