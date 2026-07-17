import tempfile
import unittest
from pathlib import Path

from sessions.repository import (
    JsonSessionRepository,
)
from sessions.service import SessionService


class SessionServiceTest(unittest.TestCase):
    def test_create_switch_and_bind(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repository = JsonSessionRepository(
                Path(tmp) / "sessions.json"
            )
            service = SessionService(
                repository=repository,
                default_workspace=r"D:\project\demo",
            )

            name, default_session = (
                service.get_active("chat-1")
            )
            self.assertEqual(
                name,
                "默认会话",
            )
            self.assertIsNone(
                default_session.thread_id
            )

            created = service.create(
                "chat-1",
                "项目A",
            )
            self.assertEqual(
                created.name,
                "项目A",
            )

            service.bind_current_thread(
                "chat-1",
                "thread-A",
            )

            service.create(
                "chat-1",
                "项目B",
            )
            switched = service.switch(
                "chat-1",
                "项目A",
            )

            self.assertEqual(
                switched.thread_id,
                "thread-A",
            )


if __name__ == "__main__":
    unittest.main()
