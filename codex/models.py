from dataclasses import dataclass, field


@dataclass(frozen=True)
class CodexResult:
    answer: str
    thread_id: str
    errors: list[str] = field(default_factory=list)
