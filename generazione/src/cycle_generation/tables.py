"""La tabella di correlazione (Excel): dal codice di un data module alla scheda e all'impianto. Il
suo formato non è fisso: si cerca il codice in ogni cella e si prende tutta la riga, con i titoli."""

import zipfile
from dataclasses import dataclass
from pathlib import Path

from openpyxl import load_workbook

from cycle_generation.documents import codes_in, same_document
from cycle_generation.errors import GenerationError


@dataclass(frozen=True)
class Table:
    """Le righe di uno o più Excel: i titoli del foglio e i valori."""

    rows: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = ()

    def find(self, codes: tuple[str, ...]) -> tuple[str, ...]:
        """Le righe che citano uno dei codici, scritte «titolo: valore»."""
        found = []
        for titles, values in self.rows:
            cited = [code for value in values for code in codes_in(value)]
            if any(same_document(code, other) for code in codes for other in cited):
                pairs = [
                    f"{title}: {value}" if title else value
                    for title, value in zip(titles, values, strict=True)
                    if value and not codes_in(value)
                ]
                found.append("; ".join(pairs))
        return tuple(dict.fromkeys(filter(None, found)))


def _text(value: object) -> str:
    return "" if value is None else " ".join(str(value).split())


def read_tables(paths: tuple[Path, ...]) -> Table:
    """Tutti i fogli. I titoli sono la prima riga con almeno due celle scritte."""
    rows: list[tuple[tuple[str, ...], tuple[str, ...]]] = []
    for path in paths:
        try:
            book = load_workbook(path, read_only=True, data_only=True)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
            raise GenerationError(
                f"La tabella non si legge ({type(error).__name__}): serve un file .xlsx."
            ) from error
        try:
            for sheet in book.worksheets:
                titles: tuple[str, ...] | None = None
                for line in sheet.iter_rows(values_only=True):
                    values = tuple(map(_text, line))
                    if titles is None:
                        if sum(map(bool, values)) >= 2:
                            titles = values
                        continue
                    if any(values):
                        width = max(len(titles), len(values))
                        blank = ("",) * width
                        rows.append(((*titles, *blank)[:width], (*values, *blank)[:width]))
        finally:
            book.close()
    return Table(tuple(rows))
