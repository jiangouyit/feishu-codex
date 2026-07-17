import re


def clean_message_text(text: str) -> str:
    value = text.strip()

    # 群聊 @机器人时，飞书文本中可能包含 @_user_1。
    value = re.sub(
        r"^@_user_\d+\s*",
        "",
        value,
    )
    return value.strip()


def split_text(
    text: str,
    limit: int,
) -> list[str]:
    value = text.strip()
    if not value:
        return [""]

    if len(value) <= limit:
        return [value]

    chunks: list[str] = []
    current = ""

    for paragraph in value.splitlines():
        candidate = (
            f"{current}\n{paragraph}".strip()
            if current
            else paragraph
        )

        if len(candidate) <= limit:
            current = candidate
            continue

        if current:
            chunks.append(current)
            current = ""

        while len(paragraph) > limit:
            chunks.append(
                paragraph[:limit]
            )
            paragraph = paragraph[limit:]

        current = paragraph

    if current:
        chunks.append(current)

    return chunks
