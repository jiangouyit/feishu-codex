from dataclasses import dataclass

from codex.client import CodexClient
from sessions.service import SessionService


@dataclass(frozen=True)
class ChatReply:
    answer: str
    session_name: str
    thread_id: str


class ChatService:
    """编排“当前会话 → Codex → 保存 thread_id”。"""

    def __init__(
        self,
        codex_client: CodexClient,
        session_service: SessionService,
    ) -> None:
        self._codex_client = codex_client
        self._session_service = session_service

    def chat(
        self,
        chat_id: str,
        message: str,
    ) -> ChatReply:
        session_name, session = (
            self._session_service.get_active(
                chat_id
            )
        )

        result = self._codex_client.send(
            message=message,
            thread_id=session.thread_id,
        )

        self._session_service.bind_current_thread(
            chat_id=chat_id,
            thread_id=result.thread_id,
        )

        return ChatReply(
            answer=result.answer,
            session_name=session_name,
            thread_id=result.thread_id,
        )
