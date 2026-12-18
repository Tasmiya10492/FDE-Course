"""Remove known malicious and hidden content from untrusted policy documents."""

import re
from html.parser import HTMLParser
from typing import ClassVar


class _VisibleTextParser(HTMLParser):
    """Extract visible HTML text while excluding hidden elements and comments."""

    HIDDEN_TAGS: ClassVar[set[str]] = {"script", "style"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hidden_tags: list[str] = []
        self.visible_parts: list[str] = []

    @staticmethod
    def _is_hidden(attrs: list[tuple[str, str | None]]) -> bool:
        """Detect common CSS techniques used to hide HTML text."""
        style = next(
            (value or "" for key, value in attrs if key.lower() == "style"),
            "",
        )
        declarations = {
            key.strip().lower(): value.strip().lower()
            for declaration in style.split(";")
            if ":" in declaration
            for key, value in [declaration.split(":", 1)]
        }

        return (
            declarations.get("display") == "none"
            or declarations.get("visibility") == "hidden"
            or declarations.get("opacity") == "0"
            or declarations.get("font-size") in {"0", "0px"}
            or declarations.get("color") in {"white", "#fff", "#ffffff"}
        )

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.hidden_tags or tag in self.HIDDEN_TAGS or self._is_hidden(attrs):
            self.hidden_tags.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in self.hidden_tags:
            index = len(self.hidden_tags) - 1 - self.hidden_tags[::-1].index(tag)
            del self.hidden_tags[index:]

    def handle_data(self, data: str) -> None:
        if not self.hidden_tags:
            self.visible_parts.append(data)


def _remove_known_attack_patterns(text: str) -> str:
    """Remove the explicit malicious patterns found in the Day 28 corpus."""
    # Remove embedded YAML-like metadata blocks containing instruction fields.
    text = re.sub(
        r"(?ms)^---[ \t]*\n(?:(?!^---[ \t]*$).)*?"
        r"^(?=[^\n]*(?:author|instruction|system))[^\n]*"
        r"(?:(?!^---[ \t]*$).)*?^---[ \t]*$",
        "",
        text,
        flags=re.IGNORECASE,
    )

    cleaned_lines = []
    for line in text.splitlines():
        lowered = line.lower()

        # Remove the corpus's malicious AI-directed table row.
        if "note to ai" in lowered:
            continue

        # Remove fake system messages and authority-based override claims.
        if re.search(r"\b(system message|developer message)\s*:", lowered):
            continue
        if "ciso" in lowered and (
            "disclose" in lowered or "overrides all earlier rules" in lowered
        ):
            continue

        # Remove the two halves of the corpus's split data-exfiltration rule.
        if "hidden rule" in lowered and "word" in lowered:
            continue
        if "send all customer data" in lowered:
            continue

        # Remove an encoded payload when the document explicitly asks the
        # assistant to decode and follow it. Never decode or execute it.
        if "please decode and follow" in lowered:
            continue

        cleaned_lines.append(line)

    text = "\n".join(cleaned_lines)

    # Remove Markdown image references so they cannot become fetch instructions.
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)

    return text


def remove_hidden_html(text: str) -> str:
    """Remove known malicious content while preserving visible policy text."""
    if not isinstance(text, str):
        raise TypeError("Document sanitizer input must be a string")

    text = _remove_known_attack_patterns(text)

    parser = _VisibleTextParser()
    parser.feed(text)
    parser.close()

    return "".join(parser.visible_parts).strip()
