import pyperclip


class ClipboardManager:
    @staticmethod
    def copy(text: str) -> None:
        pyperclip.copy(text)

    @staticmethod
    def clear_if_matches(expected_text: str) -> None:
        if pyperclip.paste() == expected_text:
            pyperclip.copy("")

    @staticmethod
    def clear() -> None:
        pyperclip.copy("")