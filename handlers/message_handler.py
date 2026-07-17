import json
import logging
from collections import defaultdict
from threading import Lock
from typing import Any

import lark_oapi as lark

from channels.feishu import FeishuMessenger
from services.chat_service import ChatService
from services.command_service import CommandService
from utils.dedup import MessageDeduplicator
from utils.text import clean_message_text, split_text


logger = logging.getLogger(__name__)


class MessageHandler:
    """把飞书事件转换为命令调用或 Codex 对话。"""

    def __init__(
        self,
        messenger: FeishuMessenger,
        chat_service: ChatService,
        command_service: CommandService,
        deduplicator: MessageDeduplicator,
        max_reply_chars: int,
    ) -> None:
        self._messenger = messenger
        self._chat_service = chat_service
        self._command_service = command_service
        self._deduplicator = deduplicator
        self._max_reply_chars = max_reply_chars
        self._chat_locks: defaultdict[
            str,
            Lock,
        ] = defaultdict(Lock)

    def handle(
        self,
        data: lark.im.v1.P2ImMessageReceiveV1,
    ) -> None:
        event = data.event
        message = event.message

        message_id = str(
            message.message_id or ""
        )
        chat_id = str(message.chat_id or "")

        if not message_id or not chat_id:
            logger.warning(
                "收到缺少 message_id/chat_id 的事件"
            )
            return

        if not self._deduplicator.accept(
            message_id
        ):
            logger.info(
                "忽略重复消息：%s",
                message_id,
            )
            return

        sender_type = getattr(
            event.sender,
            "sender_type",
            None,
        )
        if sender_type == "bot":
            return

        if message.message_type != "text":
            self._messenger.reply_text(
                message_id,
                "目前只支持文本消息。",
            )
            return

        text = self._extract_text(
            message.content
        )
        if not text:
            self._messenger.reply_text(
                message_id,
                "消息内容为空。",
            )
            return

        with self._chat_locks[chat_id]:
            self._handle_serially(
                chat_id=chat_id,
                message_id=message_id,
                text=text,
            )

    def _handle_serially(
        self,
        chat_id: str,
        message_id: str,
        text: str,
    ) -> None:
        try:
            command_result = (
                self._command_service.handle(
                    chat_id=chat_id,
                    text=text,
                )
            )

            if command_result is not None:
                self._reply_chunks(
                    message_id,
                    command_result,
                )
                return

            self._messenger.reply_text(
                message_id,
                "已收到，正在调用当前 Codex 会话……",
            )

            result = self._chat_service.chat(
                chat_id=chat_id,
                message=text,
            )

            final_text = (
                f"{result.answer}\n\n"
                f"—— 当前会话："
                f"{result.session_name}"
            )
            self._reply_chunks(
                message_id,
                final_text,
            )

        except ValueError as exc:
            self._messenger.reply_text(
                message_id,
                f"命令错误：{exc}",
            )
        except Exception as exc:
            logger.exception(
                "处理消息失败"
            )
            self._messenger.reply_text(
                message_id,
                "调用失败：\n"
                f"{str(exc)[:2800]}",
            )

    def _reply_chunks(
        self,
        message_id: str,
        text: str,
    ) -> None:
        for chunk in split_text(
            text,
            self._max_reply_chars,
        ):
            self._messenger.reply_text(
                message_id,
                chunk,
            )

    @staticmethod
    def _extract_text(
        raw_content: Any,
    ) -> str:
        try:
            content = json.loads(
                raw_content or "{}"
            )
        except json.JSONDecodeError:
            return ""

        return clean_message_text(
            str(content.get("text", ""))
        )
