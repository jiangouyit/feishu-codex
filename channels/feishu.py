import json
import logging
from concurrent.futures import ThreadPoolExecutor   # 创建线程池
# TYPE_CHECKING 在程序真正运行时通常是 False，但在类型检查工具和编辑器中会被视为 True
from typing import TYPE_CHECKING
from uuid import uuid4

# 飞书官方 Python SDK
import lark_oapi as lark
# 构建飞书回复消息请求
from lark_oapi.api.im.v1 import (
    ReplyMessageRequest,
    ReplyMessageRequestBody,
)

from app.config import Settings

if TYPE_CHECKING:
    from handlers.message_handler import MessageHandler


logger = logging.getLogger(__name__)


class FeishuMessenger:
    """只负责调用飞书 OpenAPI 回复消息。"""

    def __init__(self, settings: Settings) -> None:
        # 链式写法
        self._client = (
            lark.Client.builder()
            .app_id(settings.lark_app_id)
            .app_secret(settings.lark_app_secret)
            .log_level(_to_lark_log_level(settings.log_level))
            .build()
        )
    # 传入消息id和要回复的内容
    def reply_text(self, message_id: str, text: str) -> None:
        # ensure_ascii=False 防止中文被转义
        content = json.dumps(
            {"text": text},
            ensure_ascii=False,
        )

        request = (
            ReplyMessageRequest.builder()
            .message_id(message_id)
            .request_body(
                ReplyMessageRequestBody.builder()
                .content(content)
                .msg_type("text")       # 表示发送消息类型普通文本
                .reply_in_thread(False) # 不是在线程话题中回复
                .uuid(str(uuid4()))
                .build()
            )
            .build()
        )

        response = self._client.im.v1.message.reply(request)

        if not response.success():
            raise RuntimeError(
                "飞书回复消息失败："
                f"code={response.code}, "
                f"msg={response.msg}, "
                f"log_id={response.get_log_id()}"
            )


class FeishuBot:
    """只负责建立飞书 WebSocket 长连接并分发事件。"""

    def __init__(
        self,
        settings: Settings,
        message_handler: "MessageHandler",
    ) -> None:
        self._settings = settings               # 日志级别和配置信息
        self._message_handler = message_handler # 处理收到的消息
        # 创建线程池
        self._executor = ThreadPoolExecutor(
            max_workers=settings.worker_count,
            thread_name_prefix="feishu-codex",
        )
        # 创建事件分发器
        event_handler = (
            lark.EventDispatcherHandler.builder("", "")
            .register_p2_im_message_receive_v1(
                self._on_message
            )
            .build()
        )
        # 创建 websocket 客户端
        self._ws_client = lark.ws.Client(
            settings.lark_app_id,
            settings.lark_app_secret,
            event_handler=event_handler,
            log_level=_to_lark_log_level(settings.log_level),
        )

    def _on_message(
        self,
        data: lark.im.v1.P2ImMessageReceiveV1,
    ) -> None:
        # 把任务提交到线程池
        self._executor.submit(
            self._safe_handle,
            data,
        )

    def _safe_handle(
        self,
        data: lark.im.v1.P2ImMessageReceiveV1,
    ) -> None:
        try:
            self._message_handler.handle(data)
        except Exception:
            logger.exception("处理飞书消息时发生未捕获异常")

    def start(self) -> None:
        logging.basicConfig(
            level=getattr(
                logging,
                self._settings.log_level,
                logging.INFO,
            ),
            format=(
                "%(asctime)s | %(levelname)s | "
                "%(name)s | %(message)s"
            ),
        )

        logger.info("飞书 Codex 机器人正在启动")
        logger.info(
            "Codex workspace: %s",
            self._settings.codex_workspace,
        )
        logger.info(
            "Codex sandbox: %s",
            self._settings.codex_sandbox,
        )

        self._ws_client.start()


def _to_lark_log_level(level: str):
    mapping = {
        "DEBUG": lark.LogLevel.DEBUG,
        "INFO": lark.LogLevel.INFO,
        "WARNING": lark.LogLevel.WARNING,
        "ERROR": lark.LogLevel.ERROR,
    }
    return mapping.get(level, lark.LogLevel.INFO)
