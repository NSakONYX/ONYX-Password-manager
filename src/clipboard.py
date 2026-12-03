import threading

import pyperclip


class ClipboardManager:
    _timer: threading.Timer | None = None

    @classmethod
    def schedule_clear(cls, secret: str, delay: int) -> None:
        """Czyści schowek po `delay` sekundach, o ile nadal zawiera `secret`."""
        if cls._timer is not None:
            cls._timer.cancel()

        cls._timer = threading.Timer(delay, cls.clear_if_matches, args=(secret,))
        cls._timer.daemon = True
        cls._timer.start()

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
