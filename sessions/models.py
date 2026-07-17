from dataclasses import dataclass
from typing import Any


@dataclass
class SessionRecord:
    name: str
    thread_id: str | None
    workspace: str
    created_at: str
    updated_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "thread_id": self.thread_id,
            "workspace": self.workspace,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> "SessionRecord":
        return cls(
            name=str(data["name"]),
            thread_id=data.get("thread_id"),
            workspace=str(data.get("workspace", "")),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
        )


@dataclass
class ChatSessionState:
    active_name: str
    sessions: dict[str, SessionRecord]

    def to_dict(self) -> dict[str, Any]:
        return {
            "active_name": self.active_name,
            "sessions": {
                name: session.to_dict()
                for name, session
                in self.sessions.items()
            },
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> "ChatSessionState":
        sessions = {
            name: SessionRecord.from_dict(
                session_data
            )
            for name, session_data
            in (data.get("sessions") or {}).items()
        }
        return cls(
            active_name=str(
                data.get("active_name", "默认会话")
            ),
            sessions=sessions,
        )
