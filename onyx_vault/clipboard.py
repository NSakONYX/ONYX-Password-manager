import threading

import pyperclip


class ClipboardManager:
    _timer: threading.Timer | None = None
    _lock = threading.Lock()
    _secret: str | None = None
    _generation = 0

    @classmethod
    def copy_secret(cls, secret: str, delay: int) -> None:
        """Kopiuje hasło i zapamiętuje je do wyczyszczenia."""
        with cls._lock:
            cls.copy(secret)
            if cls._timer is not None:
                cls._timer.cancel()
                cls._timer = None
            cls._secret = secret
            cls._generation += 1
            if delay > 0:
                cls._timer = threading.Timer(
                    delay, cls.clear_secret, args=(cls._generation,)
                )
                cls._timer.daemon = True
                cls._timer.start()

    @classmethod
    def clear_secret(cls, generation: int | None = None) -> None:
        """Czyści schowek, o ile wciąż zawiera ostatnie skopiowane hasło."""
        with cls._lock:
            if generation is not None and generation != cls._generation:
                return
            if cls._timer is not None:
                cls._timer.cancel()
                cls._timer = None
            if cls._secret is not None:
                try:
                    cls.clear_if_matches(cls._secret)
                except pyperclip.PyperclipException:
                    if generation is None:
                        raise
                else:
                    cls._secret = None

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
