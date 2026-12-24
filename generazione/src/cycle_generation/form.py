"""I campi del modulo RDR (un Excel salvato in PDF): il valore sta accanto o sotto la sua etichetta,
quindi si cerca con la posizione delle parole. Un campo che non si trova resta vuoto."""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Literal

from cycle_validation.errors import IngestError
from cycle_validation.ingest.pdf import page_pieces

Where = Literal["right", "below"]


@dataclass(frozen=True)
class Field:
    """Un campo del modulo: come lo chiama l'Excel, la sua etichetta e dove sta il valore."""

    name: str
    label: str
    where: Where
    many_lines: bool = False


# Prima pagina
FRONT = (
    Field("Task No.", r"Task No\.?\s*:", "right"),
    Field("Submission No.", r"Submission No\.?\s*:", "below"),
    Field("Livello di manutenzione", r"Maint\. level\s*:", "right"),
    Field("Motore", r"Eng\. P/N\s*:", "below"),
    Field("P/N del modulo", r"Mod\. P/N\s*:", "below"),
    Field("S/N del modulo", r"Mod\. S/N\s*:", "below"),
    Field("Modulo", r"Mod\. description\s*:", "below"),
    Field("Quantità", r"Qty\s*:", "below"),
    Field("Riparazioni già fatte", r"actual\s+items\s*:|(?<!actual )\bitems\s*:", "below"),
    Field("Deviazione da", r"Deviation from\s*:", "below"),
    Field("Tipo di danno", r"Damage type\s*:", "below"),
    Field("Causa", r"Cause of deviation/defect\s*:", "below"),
    Field("Ispezionato secondo", r"Inspected i\.?a\.?w\.?\s*:", "right"),
)
# Pagina della decisione, con le domande e le firme
DECISION = (
    Field("Issue della decisione", r"Issue\s*:", "right"),
    Field("Stato del pezzo", r"Part status\s*:", "right"),
    Field("Condizione del pezzo", r"Condition of the part\s*:", "below", many_lines=True),
    Field("Categoria del difetto", r"Category deviation/defect\s*:", "right"),
    Field("Da scrivere nella log card", r"Record\s*/\s*append RDR in log card\s*:", "right"),
)
_PART = r"Part No\.?\s*:"
_PART_NAME = r"Part description\s*:"
_SERIALS = r"Part\(s\) S/N\s*:"
# Altre etichette: un valore finisce dove ne comincia una
_OTHERS = (
    r"RDR No\.?\s*:?|EJPC Ref\. No\.?\s*:|Part owner\s*:|Priority\s*:|Originator\s*:|SDR\s*:",
    r"Date raised\s*:|Name\s*:|Location\s*:|Tel No\.?\s*:|Eng\. S/N\s*:|TFT\s*:|TRT\s*:",
    r"Since (?:new|repair)|Concessions/repairs already applied to|Total No\. pages\s*:",
    r"Number of pages required|Description of deviation/defect|Decision of approval nominee",
    r"Action to prevent recurrence\s*:|Parts to be marked|Effects on important parameters",
    r"Future arising\s*:|Safety affected\s*:|Signature\s*:|Date\s*:",
    r"NATO|Page\s+\d+\s+of|RDR Excel Template|Version\s*:",
)
_LABELS = re.compile(
    "|".join([*(f.label for f in (*FRONT, *DECISION)), _PART, _PART_NAME, _SERIALS, *_OTHERS]),
    re.IGNORECASE,
)
_NOTHING = re.compile(r"[\s:./-]*(?:N\s?/\s?A)?[\s:./-]*", re.IGNORECASE)
# Quanto sotto l'etichetta può stare il valore, in altezze di riga
_REACH = 5.0


@dataclass(frozen=True)
class Part:
    """Un pezzo della prima pagina."""

    number: str
    description: str
    serials: tuple[str, ...]


@dataclass(frozen=True)
class _Span:
    """Un'etichetta o un pezzo di valore, con i suoi bordi."""

    text: str
    left: float
    right: float
    words: tuple["_Span", ...] = ()

    @property
    def middle(self) -> float:
        return (self.left + self.right) / 2


@dataclass(frozen=True)
class _Row:
    """Una riga della pagina: le etichette e i valori, da sinistra a destra."""

    bottom: float
    height: float
    labels: tuple[_Span, ...]
    values: tuple[_Span, ...]


def _row(words: list[_Span], bottom: float, height: float) -> _Row:
    """Le etichette della riga e, tra loro, i valori: due parole lontane sono due valori."""
    words = sorted(words, key=lambda word: word.left)
    text, starts = "", []
    for word in words:
        starts.append(len(text))
        text += f"{word.text} "
    labels: list[_Span] = []
    taken: set[int] = set()
    for match in _LABELS.finditer(text):
        inside = [
            i
            for i, start in enumerate(starts)
            if start < match.end() and start + len(words[i].text) > match.start()
        ]
        if inside and inside[0] not in taken:
            taken.update(inside)
            labels.append(_Span(match[0], words[inside[0]].left, words[inside[-1]].right))
    values: list[_Span] = []
    last = -2
    for i, word in enumerate(words):
        if i in taken:
            continue
        if last == i - 1 and word.left - values[-1].right <= 0.9 * height:
            before = values[-1]
            words_of = (*(before.words or (before,)), word)
            values[-1] = _Span(f"{before.text} {word.text}", before.left, word.right, words_of)
        else:
            values.append(word)
        last = i
    return _Row(bottom, height, tuple(labels), tuple(values))


class Page:
    """Una pagina del modulo."""

    def __init__(self, data: bytes, index: int) -> None:
        try:
            pieces = page_pieces(data, "rdr", index)
        except IngestError:
            pieces = []
        heights = sorted(piece.height for piece in pieces)
        height = heights[len(heights) // 2] if heights else 1.0
        grouped: list[tuple[float, list[_Span]]] = []
        for piece in sorted(pieces, key=lambda piece: -piece.bottom):
            size = (piece.right - piece.left) / max(len(piece.text), 1)
            words = [
                _Span(m[0], piece.left + size * m.start(), piece.left + size * m.end())
                # «No.:EJ1»: PDFium a volte non scrive lo spazio dopo i due punti
                for m in re.finditer(r"[^\s:]+:?|:", piece.text)
            ]
            if grouped and grouped[-1][0] - piece.bottom <= 0.5 * height:
                grouped[-1][1].extend(words)
            else:
                grouped.append((piece.bottom, words))
        self.rows = [_row(words, bottom, height) for bottom, words in grouped]

    def _find(self, label: str) -> Iterable[tuple[int, _Span]]:
        for at, row in enumerate(self.rows):
            for span in row.labels:
                if re.fullmatch(label, span.text, re.IGNORECASE):
                    yield at, span

    def _right(self, at: int, label: _Span) -> str:
        row = self.rows[at]
        after = [other.left for other in row.labels if other.left > label.left]
        end = min(after, default=float("inf"))
        found = [v.text for v in row.values if label.right <= v.left + 0.5 * row.height < end]
        return " ".join(found)

    def _below(self, at: int, label: _Span, many_lines: bool) -> str:
        start = self.rows[at]
        found: list[str] = []
        limit = start.bottom - _REACH * start.height
        for row in self.rows[at + 1 :]:
            if row.bottom < limit or any(_overlap(label, other) > 0 for other in row.labels):
                break
            near = max(row.values, key=lambda value: _overlap(label, value), default=None)
            if near is None or _overlap(label, near) <= 0:
                continue
            # due valori vicini possono sembrare uno: ogni parola va all'etichetta più vicina
            others = [other for other in start.labels if other != label]
            mine = [
                word.text
                for word in near.words or (near,)
                if all(
                    abs(word.middle - label.middle) <= abs(word.middle - other.middle)
                    for other in others
                )
            ]
            found.extend(mine)
            if not many_lines:
                break
            limit = row.bottom - 2.0 * row.height
        return " ".join(found)

    def value(self, field: Field) -> str:
        """Il valore del campo; vuoto se manca o è «N/A»."""
        for at, label in self._find(field.label):
            text = (
                self._right(at, label)
                if field.where == "right"
                else self._below(at, label, field.many_lines)
            )
            if not _NOTHING.fullmatch(text):
                return text
        return ""

    def values(self, fields: Sequence[Field]) -> dict[str, str]:
        return {field.name: self.value(field) for field in fields}

    def parts(self) -> tuple[Part, ...]:
        """I pezzi: P/N e nome a sinistra, i S/N nella griglia a destra."""
        blocks = list(self._find(_PART))
        after = [at for at, _ in self._find(r"Qty\s*:|Concessions/repairs already applied to")]
        ends = [*(at for at, _ in blocks[1:]), min(after, default=len(self.rows))]
        found = []
        for (at, label), end in zip(blocks, ends, strict=False):
            number = self._below(at, label, many_lines=False)
            if _NOTHING.fullmatch(number):
                continue
            name = next(
                (
                    self._below(row, span, many_lines=True)
                    for row, span in self._find(_PART_NAME)
                    if at < row < end
                ),
                "",
            )
            heads = [
                span.left for span in self.rows[at].labels if re.fullmatch(_SERIALS, span.text)
            ]
            # i S/N stanno a destra delle etichette del pezzo, anche a sinistra del loro titolo
            edge = label.right + 0.25 * (heads[0] - label.right) if heads else float("inf")
            serials = [
                value.text
                for row in self.rows[at + 1 : end]
                for value in row.values
                if value.left > edge and not _NOTHING.fullmatch(value.text)
            ]
            found.append(Part(number, name, tuple(serials)))
        return tuple(found)


def _overlap(one: _Span, other: _Span) -> float:
    return min(one.right, other.right) - max(one.left, other.left)
