import unittest

from codex.parser import CodexJsonlParser


class CodexJsonlParserTest(unittest.TestCase):
    def test_parse_new_session(self) -> None:
        content = "\n".join(
            [
                (
                    '{"type":"thread.started",'
                    '"thread_id":"session-001"}'
                ),
                (
                    '{"type":"item.completed",'
                    '"item":{"type":"agent_message",'
                    '"text":"测试成功"}}'
                ),
            ]
        )

        result = CodexJsonlParser().parse(content)

        self.assertEqual(
            result.thread_id,
            "session-001",
        )
        self.assertEqual(
            result.answer,
            "测试成功",
        )

    def test_resume_uses_existing_id(self) -> None:
        content = (
            '{"type":"item.completed",'
            '"item":{"type":"agent_message",'
            '"text":"继续成功"}}'
        )

        result = CodexJsonlParser().parse(
            content,
            existing_thread_id="session-002",
        )

        self.assertEqual(
            result.thread_id,
            "session-002",
        )


if __name__ == "__main__":
    unittest.main()
