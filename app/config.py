from dataclasses import dataclass
from pathlib import Path
import os
import shutil

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# 允许 codex 的沙箱模式---CODEX_SANDBOX
VALID_SANDBOXES = {
    "read-only",            # 只读模式
    "workspace-write",      # 允许 Codex 修改指定工作区中的文件
    "danger-full-access",   # 允许更广泛地访问本机文件和执行命令
}

# Settings 配置数据类
# frizen=True---实例创建后不允许重新修改字段
@dataclass(frozen=True)
class Settings:
    lark_app_id: str               # 飞书应用ID
    lark_app_secret: str           # 飞书应用密钥
    codex_bin: str                 # codex程序路径/可执行文件
    codex_workspace: Path          # codex工作目录路径
    codex_sandbox: str             # Codex 文件和命令权限模式
    codex_timeout_seconds: int     # codex调用超时秒数
    session_file: Path             # 保存飞书用户与 Codex 会话关系的文件
    max_reply_chars: int           # 最大回复字符长度
    worker_count: int              # 并发工作线程数量
    log_level: str                 # 日志级别 (INFO/DEBUG/WARNING等)

# 读取环境变量---_开头的函数表示模块内部使用函数
def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"缺少环境变量：{name}")
    return value

# 寻找 codex cli 路径
def _resolve_codex_bin(value: str) -> str:
    configured = Path(value).expanduser()       # expanduser展开~

    # 如果路径存在-exists，之后返回规范化的绝对路径
    if configured.exists():
        return str(configured.resolve())

    # 按照用户填写的命令名查找，默认查找PATH
    found = shutil.which(value)
    if found:
        return found

    # 尝试其他常见 codex 文件名
    for candidate in ("codex.exe", "codex.cmd", "codex"):
        found = shutil.which(candidate)
        if found:
            return found

    raise RuntimeError(
        "找不到 Codex CLI。请在 PowerShell 执行 `where codex`，"
        "然后将完整路径写入 .env 的 CODEX_BIN。"
    )


def load_settings() -> Settings:
    # 读取验证 codex 工作目录
    workspace = Path(
        _required_env("CODEX_WORKSPACE")
    ).expanduser().resolve()

    if not workspace.is_dir():
        raise RuntimeError(f"CODEX_WORKSPACE 不是有效目录：{workspace}")

    # 读取验证沙箱模式
    sandbox = os.getenv("CODEX_SANDBOX", "read-only").strip()
    if sandbox not in VALID_SANDBOXES:
        raise RuntimeError(
            "CODEX_SANDBOX 必须是 read-only、workspace-write "
            "或 danger-full-access。"
        )

    # 会话文件路径
    session_file_raw = os.getenv(
        "SESSION_FILE",
        str(PROJECT_ROOT / "data" / "codex_sessions.json"),
    )
    session_file = Path(session_file_raw).expanduser()
    if not session_file.is_absolute():
        session_file = (PROJECT_ROOT / session_file).resolve()

    return Settings(
        lark_app_id=_required_env("LARK_APP_ID"),
        lark_app_secret=_required_env("LARK_APP_SECRET"),
        codex_bin=_resolve_codex_bin(
            os.getenv("CODEX_BIN", "codex").strip()
        ),
        codex_workspace=workspace,
        codex_sandbox=sandbox,
        codex_timeout_seconds=int(
            os.getenv("CODEX_TIMEOUT_SECONDS", "300")
        ),
        session_file=session_file,
        max_reply_chars=int(
            os.getenv("MAX_REPLY_CHARS", "3500")
        ),
        worker_count=int(
            os.getenv("WORKER_COUNT", "4")
        ),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
    )
