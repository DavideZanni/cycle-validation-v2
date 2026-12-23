"""Il data module (DM) caricato dall'utente con un ciclo di lavaggio (MG239).

Com'è fatto (mostrato dall'utente il 23-12): in inglese, in prima pagina «DMC:» con il codice
`E2-…` e in fondo a ogni pagina di nuovo il codice e «Effectivity: <motore>, <versione>». Nel testo
i passi del lavaggio, che citano altri data module: il codice del file non è uno qualsiasi.
Non scrive la scheda PG né, in quello visto, RN e P/N. Niente modello: solo il codice.
"""

import re
from collections import Counter
from dataclasses import dataclass, field

from cycle_validation.extract.technical_sheet import (
    DATA_MODULE,
    PART_NUMBER,
    RN_CODE,
    TechnicalSheet,
)
from cycle_validation.ingest.pdf import PdfDocument

_CODE_LABEL = re.compile(rf"\bDMC\s*:?\s*({DATA_MODULE.pattern})", re.IGNORECASE)
_EFFECTIVITY = re.compile(r"\bEffectivity\s*:\s*([A-Z]{1,4}\d{2,4})\s*,\s*([^\n]*)", re.IGNORECASE)
# la versione: «101», «MK101»; non le cifre di un codice sulla stessa riga
_VERSION = re.compile(r"(?<![\w-])(?:MK\s?)?(\d{1,4})(?![\w-])", re.IGNORECASE)
# «METHOD B»: la lettera è maiuscola («the method a …» no)
_METHOD = re.compile(r"\b(?i:MET(?:HOD|ODO)S?)\b[\s:\"'«“(]*([A-Z0-9])\b")
# Un codice che è solo l'inizio dell'altro vale se ha almeno questi pezzi (`E2-A-70-20-00-01A`)
_MIN_PARTS = 6


@dataclass(frozen=True)
class DataModule:
    """Un data module letto."""

    code: str | None
    pages: int
    engine: str | None = None
    versions: frozenset[str] = frozenset()
    methods: frozenset[str] = frozenset()
    rns: int = 0
    part_numbers: int = 0
    text: str = field(default="", repr=False)  # MG261: i valori che gli altri documenti non dicono

    def is_cited(self, code: str) -> bool:
        """Il codice scritto nel DT è di questo file (nella cella può mancare la fine)."""
        if not self.code or not code:
            return False
        own, cited = self.code.upper().split("-"), code.upper().rstrip("-").split("-")
        size = min(len(own), len(cited))
        return own == cited or (size >= _MIN_PARTS and own[:size] == cited[:size])


def _own_code(pages: list[str]) -> str | None:
    """Il codice accanto a «DMC:»; se non si legge, quello scritto su più pagine."""
    for text in pages:
        if label := _CODE_LABEL.search(text):
            return str(label[1]).rstrip("-").upper()
    seen: Counter[str] = Counter()
    for text in pages:
        seen.update({code.upper() for code in DATA_MODULE.findall(text)})
    most = seen.most_common(2)
    if not most or (len(most) > 1 and most[0][1] == most[1][1]):
        return None  # a pari pagine non si sa quale è il suo
    return most[0][0].rstrip("-")


def parse_data_module(document: PdfDocument) -> DataModule:
    """Codice, motore e versioni, metodi del data module."""
    pages = [page.text for page in document.pages]
    text = "\n".join(pages)
    effectivity = _EFFECTIVITY.findall(text)
    return DataModule(
        code=_own_code(pages),
        pages=len(pages),
        engine=effectivity[0][0].upper() if effectivity else None,
        versions=frozenset(v for _, rest in effectivity for v in _VERSION.findall(rest)),
        methods=frozenset(_METHOD.findall(text)),
        rns=len({code.upper() for code in RN_CODE.findall(text)}),
        part_numbers=len(set(PART_NUMBER.findall(text))),
        text=text,
    )


def describe_data_module(module: DataModule, sheets: list[TechnicalSheet]) -> str:
    """Il data module letto, senza codici (per `prova-ej200 --diagnosi --dm`, da mandare in
    foto): che cosa c'è dentro e in quali operazioni un DT lo cita."""
    cited = [
        sheet.operation or "?"
        for sheet in sheets
        if any(module.is_cited(code) for row in sheet.rows for code in row.modules)
    ]
    return (
        f"  pagine {module.pages}, codice {'sì' if module.code else 'non letto'}, motore "
        f"{'sì' if module.engine else 'no'}, versioni {len(module.versions)}, metodi "
        f"{' '.join(sorted(module.methods)) or 'nessuno'}, RN scritte {module.rns}, P/N scritti "
        f"{module.part_numbers}; scritto nei DT: {', '.join(cited) or 'nessuno'}"
    )
