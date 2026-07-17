import json

from codex.models import CodexResult


class CodexJsonlParser:
    """解析 `codex exec --json` 输出的 JSONL 事件流。"""

    def parse(
        self,
        stdout_text: str,
        existing_thread_id: str | None = None,
    ) -> CodexResult:
        thread_id = existing_thread_id
        answers: list[str] = []
        errors: list[str] = []
        plain_lines: list[str] = []

        for raw_line in stdout_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue

            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                plain_lines.append(line)
                continue

            event_type = event.get("type")

            if event_type == "thread.started":
                value = event.get("thread_id")
                if value:
                    thread_id = str(value)

            elif event_type == "item.completed":
                item = event.get("item") or {}
                if (
                    item.get("type") == "agent_message"
                    and item.get("text")
                ):
                    answers.append(
                        str(item["text"]).strip()
                    )

            elif event_type in {"error", "turn.failed"}:
                message = (
                    event.get("message")
                    or (event.get("error") or {}).get("message")
                    or json.dumps(
                        event,
                        ensure_ascii=False,
                    )
                )
                errors.append(str(message))

        answer = answers[-1] if answers else ""
        if not answer and plain_lines:
            answer = "\n".join(plain_lines).strip()

        if not thread_id:
            raise RuntimeError(
                "Codex 输出中没有 thread_id，"
                "无法保存或恢复原生会话。"
            )

        if not answer:
            detail = "\n".join(errors)
            raise RuntimeError(
                "Codex 没有返回最终答复。"
                + (f"\n{detail}" if detail else "")
            )

        return CodexResult(
            answer=answer,
            thread_id=thread_id,
            errors=errors,
        )
