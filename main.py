from app.config import load_settings
from channels.feishu import FeishuBot, FeishuMessenger
from codex.client import CodexClient
from handlers.message_handler import MessageHandler
from services.chat_service import ChatService
from services.command_service import CommandService
from sessions.repository import JsonSessionRepository
from sessions.service import SessionService
from utils.dedup import MessageDeduplicator


def build_application() -> FeishuBot:
    settings = load_settings()

    session_repository = JsonSessionRepository(settings.session_file)
    session_service = SessionService(
        repository=session_repository,
        default_workspace=str(settings.codex_workspace),
    )

    codex_client = CodexClient(settings)
    chat_service = ChatService(
        codex_client=codex_client,
        session_service=session_service,
    )
    command_service = CommandService(
        session_service=session_service,
        settings=settings,
    )

    messenger = FeishuMessenger(settings)
    message_handler = MessageHandler(
        messenger=messenger,
        chat_service=chat_service,
        command_service=command_service,
        deduplicator=MessageDeduplicator(max_size=1000),
        max_reply_chars=settings.max_reply_chars,
    )

    return FeishuBot(
        settings=settings,
        message_handler=message_handler,
    )


def main() -> None:
    application = build_application()
    application.start()


if __name__ == "__main__":
    main()
