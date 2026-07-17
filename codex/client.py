import os
from pathlib import Path
import subprocess

from app.config import Settings
from codex.models import CodexResult
from codex.parser import CodexJsonlParser


class CodexClient:
    """负责构造命令、启动 Codex CLI、解析结果。"""

    def __init__(
        self,
        settings: Settings,
        parser: CodexJsonlParser | None = None,
    ) -> None:
        self._settings = settings
        self._parser = parser or CodexJsonlParser()

    def send(
        self,
        message: str,
        thread_id: str | None,
    ) -> CodexResult:
        command = self._build_command(thread_id)

        completed = self._run_process(
            command=command,
            stdin_text=self._build_prompt(
                message=message,
                is_new_session=thread_id is None,
            ),
        )

        if completed.returncode != 0:
            details = (
                completed.stderr.strip()
                or completed.stdout.strip()
                or "没有错误详情"
            )
            raise RuntimeError(
                f"Codex 执行失败，退出码："
                f"{completed.returncode}\n{details[-3000:]}"
            )

        return self._parser.parse(
            stdout_text=completed.stdout,
            existing_thread_id=thread_id,
        )

    def _build_command(
        self,
        thread_id: str | None,
    ) -> list[str]:
        common = [
            self._settings.codex_bin,
            "--ask-for-approval",
            "never",
            "--cd",
            str(self._settings.codex_workspace),
            "exec",
            "--json",
            "--sandbox",
            self._settings.codex_sandbox,
        ]

        if thread_id:
            return [
                *common,
                "resume",
                thread_id,
                "-",
            ]

        return [*common, "-"]

    def _run_process(
        self,
        command: list[str],
        stdin_text: str,
    ) -> subprocess.CompletedProcess[str]:
        creationflags = 0
        if os.name == "nt":
            creationflags = getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0,
            )

        executable_suffix = Path(
            command[0]
        ).suffix.lower()

        # npm 全局安装的 Codex 在 Windows 上经常是 codex.cmd。
        if (
            os.name == "nt"
            and executable_suffix in {".cmd", ".bat"}
        ):
            command_text = subprocess.list2cmdline(
                command
            )
            return subprocess.run(
                command_text,
                input=stdin_text,
                text=True,
                capture_output=True,
                timeout=self._settings.codex_timeout_seconds,
                cwd=str(
                    self._settings.codex_workspace
                ),
                shell=True,
                creationflags=creationflags,
                encoding="utf-8",
                errors="replace",
                check=False,
            )

        return subprocess.run(
            command,
            input=stdin_text,
            text=True,
            capture_output=True,
            timeout=self._settings.codex_timeout_seconds,
            cwd=str(
                self._settings.codex_workspace
            ),
            shell=False,
            creationflags=creationflags,
            encoding="utf-8",
            errors="replace",
            check=False,
        )

    def _build_prompt(
        self,
        message: str,
        is_new_session: bool,
    ) -> str:
        if not is_new_session:
            return message

        return (
            "你正在通过飞书机器人与用户对话。"
            "请直接输出适合发送到飞书的最终答复；"
            "不要输出内部进度日志，也不要声称完成了"
            "实际未完成的操作。\n\n"
            f"用户消息：{message}"
        )
