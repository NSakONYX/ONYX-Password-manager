from difflib import SequenceMatcher


class searchEngine:
    def search_by_service(
        self,
        entries: list[tuple[int, str, str]],
        query: str,
        limit: int = 10,
        min_score: float = 40.0,
    ) -> tuple[int, str, str]:
        """
        Metoda która przeszukuje wszystkie wpisy w bazie danych i zwraca
        najlepiej dobrane dla konkretnego zapytania na podstawie nazwy serwisu.
        """

        return self._search_column(
            entries, query, col_idx=1, limit=limit, min_score=min_score
        )

    def search_by_login(
        self,
        entries: list[tuple[int, str, str]],
        query: str,
        limit: int = 10,
        min_score: float = 40.0,
    ) -> list[tuple[int, str, str]]:
        """
        Metoda która przeszukuje wszystkie wpisy w bazie danych i zwraca
        najlepiej dobrane dla konkretnego zapytania na podstawie loginu.
        """

        return self._search_column(
            entries, query, col_idx=2, limit=limit, min_score=min_score
        )

    def _search_column(
        self,
        entries: list[tuple[int, str, str]],
        query: str,
        col_idx: int,
        limit: int,
        min_score: float,
    ) -> list[tuple[int, str, str]]:
        """Metoda odpowiedzialna za logike wyszukiwania każdego wpisu i sortowanie outputu."""

        que = query.strip().casefold()
        if not que:
            return entries

        scored: list[tuple[float, tuple[int, str, str]]] = []

        for entry in entries:
            score = self._score.field(que, entry[col_idx])
            if score >= min_score:
                scored.append((score, entry))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [entry for _, entry in scored[:limit]]

    @staticmethod
    def _score_field(query: str, field_value: str) -> float:
        """Metoda prywatna odpowiedzialna za punktacje wyników, na której podstawie są one wyświetlane"""
        text = field_value.casefold()
        if not text:
            return 0.0

        if text == query:
            return 100.0
        if text.startswith(query):
            return 85.0 + 15.0 * (len(query) / len(text))
        if query in text:
            return 65.0 + 15.0 * (len(query) / len(text))

        full_ratio = SequenceMatcher(None, query, text).ratio()
        prefix_ratio = SequenceMatcher(None, query, text[: len(query) + 2]).ratio()
        return max(full_ratio, prefix_ratio) * 60.0
