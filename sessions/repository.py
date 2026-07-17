import json
from pathlib import Path
from threading import RLock
from typing import Any


class JsonSessionRepository:
    """只负责会话状态文件的读取和原子写入。"""

    def __init__(self, file_path: Path) -> None:
        self._file_path = file_path
        self._lock = RLock()

    def load(self) -> dict[str, Any]:
        with self._lock:
            if not self._file_path.exists():
                return {
                    "version": 1,
                    "chats": {},
                }

            try:
                data = json.loads(
                    self._file_path.read_text(
                        encoding="utf-8"
                    )
                )
            except (
                OSError,
                json.JSONDecodeError,
            ) as exc:
                raise RuntimeError(
                    f"会话文件读取失败："
                    f"{self._file_path}"
                ) from exc

            if not isinstance(data, dict):
                raise RuntimeError(
                    "会话文件根节点必须是 JSON 对象。"
                )

            data.setdefault("version", 1)
            data.setdefault("chats", {})
            return data

    def save(self, data: dict[str, Any]) -> None:
        with self._lock:
            self._file_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            temp_path = self._file_path.with_suffix(
                self._file_path.suffix + ".tmp"
            )
            temp_path.write_text(
                json.dumps(
                    data,
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            temp_path.replace(self._file_path)
