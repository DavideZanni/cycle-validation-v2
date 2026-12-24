"""Parser della stampa reale del modulo PVRM320 («CICLO DI LAVORAZIONE»), MOS ed EJ200.

Il formato è quello della stampa aziendale: testata ripetuta a ogni pagina
(`CICLO :`, `DESCR.CICLO :`, `PROGETTO...`, `RIPARAZIONE :`, `NOTE.......`), poi una tabella a
colonne separate da asterischi:

    TARGA       * NUM.   *    DESCRIZIONE  OPERAZIONE            *
    C.RESP.     * OPER   *                                       * PRE
    <targa>     * 010    *  testo italiano
    <c.resp>    *        *  * * * * * * *   (separatore)
                *        *  testo inglese
    SCHEDA : X  *        *  SP.ORIG. <specifica>
    -------------------------------------------------   (fine operazione)

Le operazioni che proseguono sulla pagina dopo (`*** CONTINUAZIONE DALLA PAGINA PRECEDENTE ***`)
si uniscono per numero; le righe senza numero in cima a una pagina restano all'operazione
rimasta aperta alla fine della pagina prima. Un blocco di testo senza numero che non continua
nulla è un errore di estrazione (mai righe perse in silenzio), tranne il blocco dopo il banner
di fine pagina `*** C O N T I N U A ***`: nelle stampe vere è il seguito di un'operazione della
pagina rimasta a metà frase (solo la prima riga in tabella, senza la parte in inglese), e va a
quella se è una sola (vedi `_truncated`). Il piè dell'ultima pagina riporta
`RIP: <riparazione> OEM: <manuale>`.

Cosa si assume (da confermare sui PDF veri): la colonna TARGA è la targa macchina (la riga
`NOTE` non ne ha una), la seconda riga della colonna (centro responsabile) non si
estrae (la targa si legge solo sulla riga che porta il numero), il codice di riparazione
dell'operazione è la `RIPARAZIONE :` della testata della pagina dove l'operazione compare,
la riga `SCHEDA :` in fondo al blocco può non avere gli asterischi di colonna, il manuale di
un ciclo civile è l'OEM del piè e il task sta in `NOTE`, i riferimenti EJ200 sono le RDR, RN
ed EF citate nel testo. I glifi d'asterisco ammessi sono in `_STAR_GLYPHS`.
"""

import re
from dataclasses import dataclass, field
from datetime import date

from cycle_validation.checks.languages import LANGUAGE_SEPARATOR
from cycle_validation.domain.cycle import Cycle, Operation, ProcessSheet, Source
from cycle_validation.errors import ExtractionError
from cycle_validation.ingest.pdf import PdfDocument, PdfPage
from cycle_validation.text import normalize_code, without_issue

# Glifi che l'estrazione dal PDF o una trascrizione possono restituire al posto di `*`:
# si riportano tutti all'asterisco prima di leggere le righe.
_STAR_GLYPHS = str.maketrans(dict.fromkeys("•★∗＊⁎✱", "*"))
# MG120: nel ciclo combinato la colonna NUM. OPER ha, sotto il numero nuovo, il numero e la
# riparazione d'origine («010/A4»); le righe di continuazione portano solo quello.
_ROW = re.compile(
    r"^(?P<left>[^*]{0,22}?)\*\s*"
    r"(?:(?P<num>\d{3})|(?P<origin>\d{3})/(?P<origin_repair>[A-Z0-9]{1,4}))?"
    r"\s*\*(?P<right>.*)$"
)
# MG120: stampa del ciclo combinato (più riparazioni in un ciclo): stessa tabella, altro
# programma, separatori «=» al posto del tratteggio.
_COMBINED = re.compile(r"C\s?I\s?C\s?L\s?O\s+C\s?O\s?M\s?B\s?I\s?N\s?A\s?T\s?O\b")
_TRAILING_STAR = re.compile(r"\s*\*(?:\s+PRE)?\s*$")
_STAR_RULE = re.compile(r"^(?:\*\s*){5,}$")
_DASHES = re.compile(r"^\s*-{10,}\s*$")
_EQUALS = re.compile(r"^\s*={10,}\s*$")
# Banner di fine pagina a lettere spaziate. Nelle stampe DR vere (21-11-2026) dopo il banner
# c'è il seguito di un'operazione della pagina che in tabella si ferma a metà frase.
PAGE_END_BANNER = re.compile(r"C\s+O\s+N\s+T\s+I\s+N\s+U\s+A\b")
_CONTINUED_FROM = re.compile(r"CONTINUAZIONE DALLA PAGINA PRECEDENTE", re.IGNORECASE)
_CONTINUES_ON = re.compile(
    r"CONTINUA ALLA PAGINA SEGUENTE|C\s*O\s*N\s*T\s*I\s*N\s*U\s*A\s*\*", re.IGNORECASE
)
# data di modifica sopra il blocco, con o senza "D.T."
_DT = re.compile(r"^(?:D\.T\.\s+)?\d{2}-\d{2}-\d{2}$")
# MG198: con «D.T.» è la data del DT dell'operazione scritta sotto (gg-mm-aa),
# anche in fondo alla riga di un titolo («* FASE VITALE *   D.T. 01-02-30», MG201)
_DT_DATE = re.compile(r"(?:^|\*)\s*D\.T\.\s*(\d{2})-(\d{2})-(\d{2})$")
# MG234: la stampa «CON TEMPI» ha altre colonne dopo la descrizione: tempi di preparazione e
# lavoro («5,000  10,000*»), «P C D O» («0 1») e il resto. Non sono testo dell'operazione.
_TIMES_LAYOUT = re.compile(r"\bT\s?E\s?M\s?P\s?I\b")
_TIMES = re.compile(r"\s*\*?\s*(?:\d{1,4}[.,]\d{1,3}\s*){1,2}\*\s*\d\s+\d(?:\s*\*.*|\s*)$")
_TIMES_COLUMNS = re.compile(
    r"(?P<text>(?:^|\*)\s*D\.T\.\s*\d{2}-\d{2}-\d{2}|^\*+\s*[^*\s][^*]*\*+)(?:\s*\*)+$"
)
# la testata di quella stampa ha due campi in più in fondo alle righe
_LAST_FIELDS = re.compile(r"\s+(?:DATA\s+EMISS|EDIZIONE)\s*(?:\.{2,}|:).*$")
# MG201: la data in fondo alla riga di un titolo («* FASE VITALE *   D.T. 01-02-30»)
_HEADING_DT = re.compile(r"(?<=\*)\s*D\.T\.\s*\d{2}-\d{2}-\d{2}$")
# MG136: riga spostata a sinistra, con una sola colonna di asterischi prima del testo
# («         *          PARENT MATERIAL: INCO718      *»): è testo dell'operazione in corso
_SHIFTED = re.compile(r"^\s{5,}\*\s{3,}(?P<text>[^*\s][^*]*?)\s*\*?\s*$")
# Riga con i codici del data-module dell'operazione: "SP.ORIG. <codice>   SP.FIAT [<codice>]".
# Lo SP.FIAT è quasi sempre vuoto. Un codice contiene almeno una cifra, così una sigla vuota
# non prende come codice la sigla che segue.
_SP_LINE = re.compile(r"^\s*SP\.(?:ORIG|FIAT)\b")
# la colonna dei codici in fondo a una riga di testo: «… ADJACENT AREAS. * SP.ORIG. <task> SP.FIAT»
_SP_TAIL = re.compile(r"\s*\*?\s*\bSP\.(?:ORIG|FIAT)\b.*$")
# «SP.ORIG. <manuale> 70-43-31»: manuale e sezione insieme, non il solo codice del manuale
_SP_CODE = re.compile(
    r"\bSP\.(?P<kind>ORIG|FIAT)\.?\s+"
    r"(?P<code>[A-Z]{2,5}\d{3,7} \d{2}-\d{2}-\d{2}\S*|(?!SP\.)(?=\S*\d)\S+)"
    # MG133: la lettera dopo il codice SP.ORIG. della riga SCHEDA è la classe, come la mostra la v1
    r"(?:\s+(?P<grade>[A-Z])(?=\s|$))?"
)
_TOOLING_HEADER = re.compile(r"^\*?\s*ATTREZZATURA PREVISTA", re.IGNORECASE)
_TOOLING_CODE = re.compile(r"^[A-Z]\d{7}\s+\S")
_FILL_IN = re.compile(r"\.{5,}")
# MG120: il ciclo combinato scrive «SCHEDA   <codice>», senza i due punti (allora il codice
# deve avere una cifra: «SCHEDA DIFETTI» è testo)
_SHEET = re.compile(r"^SCHEDA(?:\s*:|\s+(?=[A-Z0-9-]*\d)|\s*$)\s*(?P<code>.*)$", re.IGNORECASE)
# la riga SCHEDA in fondo al blocco è più larga della colonna TARGA e non ha asterischi:
# "SCHEDA : PG 900        SP.ORIG. X1Y22300001Z999ZZ     SP.XXXX"
_SHEET_LINE = re.compile(
    r"^\s*SCHEDA(?:\s*:|\s+(?=[A-Z0-9-]*\d)|\s*$)\s*(?P<code>.*?)\s*(?:\bSP\.(?:ORIG|FIAT)\b.*)?$",
    re.IGNORECASE,
)
# riparazione nella testata ripetuta a ogni pagina: vale per le operazioni di quella pagina.
# Solo spazi e tab, mai l'a capo: un campo vuoto non prende la parola della riga dopo (27-11)
_PAGE_REPAIR = re.compile(
    r"^[ \t]*RIPARAZIONE[ \t]*:[ \t]*(?P<repair>\S+)", re.IGNORECASE | re.MULTILINE
)
# Il task per intero: codice completo (70-42-00-350-002) o sezione con tipo e numero
# (72-00-00 REPAIR 001). Il codice completo va letto tutto: tagliato alle prime tre coppie
# non corrisponde a nessun task del manuale. Vale anche SUBTASK, che sta dentro un task.
_TASK = re.compile(
    r"\b(?:SUB-?)?TASK\s+(\d{2}-\d{2}-\d{2}(?:-\d{3}-\d{3}|,?\s+(?:REPAIR|INSPECTION|CHECK|CLEANING)\s+\d+)?)"
    r"(?![\dA-Za-z-])",
    re.IGNORECASE,
)
# MG143 (7-12): un codice completo di task scritto senza «TASK» davanti («SECONDO MANUALE …
# <codice> 3.A», «REFER TO … <codice>»): la forma a cinque gruppi è solo dei task. Come la v1.
_FULL_TASK_IN_TEXT = re.compile(r"(?<![\dA-Za-z-])\d{2}-\d{2}-\d{2}-\d{3}-\d{3}(?![\dA-Za-z-])")
# Fonti EJ200: il codice dopo la parola RDR, RN o EF ("DELLA RDR EJ00010X-01"); i codici RN
# ed EF si riconoscono anche da soli, perché cominciano con il tipo ("RN-EJ-000-0000-01",
# "EF000A0000-01"). Un codice contiene almeno una cifra: "RDR ALLEGATA" non è un riferimento.
_CODE = r"(?=[A-Z0-9-]*\d)[A-Z0-9]+(?:-[A-Z0-9]+)*"
_REFERENCE = re.compile(rf"\b(?:RDR|RN|EF)\s+({_CODE})|\b(RN-{_CODE}|EF\d[A-Z0-9]*(?:-[A-Z0-9]+)*)")
# Punto della fonte citato accanto al codice: "RDR EJ00010X-01 PAR. 1.1" oppure
# "AL PAR. 1.1 DELLA RDR EJ00010X-01". "RIF. SD S00/00000" è un riferimento di richiesta, non un punto.
_POINT = (
    r"(?:PAR(?:AGRAFO|A)?|FIG(?:URA)?|TAB(?:ELLA)?|SEZ(?:IONE)?|STEP|PUNTO)\.?\s*"
    r"\d+(?:\.\d+)*[A-Z]?\b"
)
_SECTION_AFTER = re.compile(rf"^[\s,;:(]*(?:(?:AL|ALLA|DEL|DELLA)\s+)?({_POINT})")
_SECTION_BEFORE = re.compile(
    rf"({_POINT})[\s,]*(?:(?:DEL|DELLA|DELLE|DELL')\s*)?(?:(?:RDR|RN|EF)\s+)?$"
)
# MG258 (2.4): la voce «Fonte OEM: … / Change: … / Task: …» sotto un'operazione EJ200. Un Task RN è
# già una fonte (`_REFERENCE`); un Task data module è un codice dell'operazione
_OPERATION_TASK = re.compile(
    r"\bTASK\b[\s.]*:(?P<codes>(?:[\s,;&/]*(?:E\s+)?E2-?[A-Z0-9]+(?:-[A-Z0-9]+)*)+)", re.IGNORECASE
)
_TASK_MODULE = re.compile(r"\bE2-?[A-Z0-9]+(?:-[A-Z0-9]+)*", re.IGNORECASE)
_OPERATION_OEM = re.compile(r"\bFONTE\s+OEM\b[\s.]*:\s*(?P<oem>(?=\S*\d)[A-Z0-9-]+)", re.IGNORECASE)
# MG258 (2.1): il P/N nel campo «DISEGNO» della testata, quando c'è
_DRAWING = re.compile(r"\bDISEGNO\b[\s.:]*(?P<value>[A-Z]{2}\d{4,6}[GP]\d{2})(?![A-Z0-9-])")
_FOOTER = re.compile(r"^\s*RIP\s*:\s*(?P<repair>\S+)\s+OEM\s*:\s*(?P<oem>\S+)", re.IGNORECASE)
# Task nella colonna NOTE della testata, accanto alla riparazione: «72-00-00 REPAIR 001»,
# «CIR 72-00-00, REPAIR 001», «BLENDING 72-00-00-200-801» (una parola prima del codice) o la
# sola sezione «CIR 72-00-00». Si prende il primo codice con la forma di una sezione ATA.
_TASK_NOTE = re.compile(
    r"(?<![\dA-Za-z-])(?P<section>\d{2}-\d{2}-\d{2})"
    r"(?:(?P<full>-\d{3}-\d{3})|\s*,?\s*(?P<kind>REPAIR|INSPECTION|CHECK|CLEANING)\s+(?P<number>\d{3}))?"
    r"(?![\dA-Za-z-])",
    re.IGNORECASE,
)
# MG113: nella riga NOTE la stampa scrive i manuali da seguire con il loro task, una coppia
# per riga: «<manuale> TASK <codice>», «<manuale> SUBTASK <codice>» (il manuale anche con uno
# spazio tra lettere e cifre). Il codice si legge come quello della nota in testata.
_NOTE_PAIR = re.compile(
    r"(?<![A-Z0-9])(?P<manual>[A-Z]{2,5} ?\d{3,7})\s+(?:SUB)?TASK\s+(?=(?P<rest>.{0,40}))"
)
# MG120: anche al contrario, «TASK <codice> DEL MANUALE <manuale>» («... MANUAL <manuale>»),
# come nella riga NOTE dei cicli combinati.
_NOTE_PAIR_AFTER = re.compile(
    r"\b(?:SUB)?TASK\s+(?P<rest>[\d-]{8,20}(?:,?\s+(?:REPAIR|INSPECTION|CHECK|CLEANING)\s+\d{3})?)"
    r"[\s,.]+(?:(?:DEL|OF)\s+(?:THE\s+)?)?MANUALE?\s+(?P<manual>[A-Z]{2,5} ?\d{3,7})\b"
)
# Richiesta di riparazione nella nota in testata dei DR («S26/00001»): non è un tipo di lavoro.
_REQUEST = re.compile(r"\bS\d{2}/\d{4,6}\b")
# Riparazione e nota nella testata di ogni pagina.
_PAGE_REPAIR_NOTE = re.compile(
    r"^[ \t]*RIPARAZIONE[ \t]*:[ \t]*(?P<repair>\S+)(?:[ \t]+(?P<note>\S.*?))?[ \t]*$",
    re.IGNORECASE | re.MULTILINE,
)


# MG196: la PVRM340 ha la tabella della PVRM320 e una testata diversa, mai vista (21-12: non
# ci saranno stampe vere). La PVRM320 si legge come sempre; i campi che restano vuoti si
# cercano con etichette scritte in altri modi, in qualsiasi punto della riga, con «:» o con i
# puntini, oppure in una riga di sole etichette con i valori sotto, in colonna.
_TABLE_HEAD = re.compile(r"\bTARGA\s*\*\s*NUM\.?\s*\*\s*DESCRIZIONE\s+OPERAZIONE\b", re.IGNORECASE)
# seconda riga dei titoli della tabella, «C.RESP.» (MG205: anche «C. RESP», «C RESP.»)
_TABLE_HEAD_2 = re.compile(r"\bC\s?[. ]\s*RESP\b", re.IGNORECASE)
_LOOSE_LABELS = {
    # prima la descrizione: contiene la parola CICLO
    "cycle_description": (
        r"DESCR(?:IZIONE|\.)?(?:\s*(?:DEL\s+)?CICLO)?|(?:CYCLE\s+)?DESCRIPTION|CYCLE\s+DESCR\.?"
    ),
    "cycle_code": (
        r"(?:COD(?:ICE|\.)?\s*|N(?:UM(?:ERO|\.)?|\.|R\.?)?\s*)?CICLO"
        r"|CYCLE(?:\s+(?:CODE|N(?:O|R|UMBER)?\.?))?"
    ),
    "engine_model": r"PROGETTO|MODELLO(?:\s+MOTORE)?|MOTORE|ENGINE(?:\s+MODEL)?",
    "repair_code": r"(?:COD(?:ICE|\.)?\s*)?RIPARAZIONE|REPAIR(?:\s+CODE)?|RIP",
    "note": r"NOTES?|NOTA",
}
_LOOSE_LABEL = "|".join(f"(?P<{key}>{value})" for key, value in _LOOSE_LABELS.items())
# un'etichetta comincia la riga o viene dopo uno spazio; poi «:» o i puntini. Uno solo, perché
# l'estrazione dal PDF riduce a uno gli spazi tra le colonne (MG203, 22-12); allora «TIPO
# CICLO :» e «MODIFICHE DELLA RIPARAZIONE :» sono altre etichette
_LOOSE_FIELD = re.compile(
    rf"(?:^|(?<=\s))(?<!TIPO )(?<!STATO )(?<!DATA )(?<!DELLA )(?<!DEL )"
    rf"(?:{_LOOSE_LABEL})\s*(?:\.{{2,}}\s*:?|\.?\s*:)\s*",
    re.IGNORECASE,
)
# un'etichetta qualsiasi (anche non conosciuta) dopo due spazi, o una delle altre della
# PVRM320 dopo uno: lì finisce il valore
_ANY_LABEL = re.compile(
    r"\s{2,}(?=[A-Z][A-Z0-9 ./]{0,30}?\s*(?:\.{2,}|:)(?:\s|$))"
    r"|\s+(?=(?:TIPO\s+CICLO|DISEGNO|STATO|PAG|DATA)\b[^:]{0,12}?(?:\.|:))",
    re.IGNORECASE,
)
# MG205: il codice di un ciclo militare comincia con EJ e altre due lettere
_MILITARY_CODE = re.compile(r"EJ[A-Z]{2}-\d{6}")
# MG203: il codice del ciclo riconosciuto dalla forma, quando l'etichetta non basta
_CYCLE_SHAPE = re.compile(r"(?<!\S)[A-Z]{3,5}-\d{6,}[A-Z0-9]*(?:-[A-Z0-9]+)+(?!\S)")
# riga di sole etichette: i valori sono nella riga sotto, nelle stesse colonne
_LABEL_ONLY = re.compile(rf"(?:^|(?<=\s\s))(?:{_LOOSE_LABEL})(?=\s{{2,}}|\s*$)", re.IGNORECASE)


def _header_lines(page_text: str) -> list[str]:
    """Le righe sopra la tabella (tutta la pagina se la tabella non c'è)."""
    lines = page_text.translate(_STAR_GLYPHS).splitlines()
    end = next(
        (
            i
            for i, line in enumerate(lines)
            if _TABLE_HEAD.search(line) or _TABLE_HEAD_2.search(line)
        ),
        len(lines),
    )
    return lines[:end]


def _field_name(match: re.Match[str]) -> str:
    return next(key for key in _LOOSE_LABELS if match[key] is not None)


def loose_header(page_text: str) -> dict[str, str]:
    """MG196, MG203: i campi della testata scritti in un altro modo (PVRM340)."""
    fields: dict[str, str] = {}
    lines = _header_lines(page_text)
    for index, line in enumerate(lines):
        found = list(_LOOSE_FIELD.finditer(line))
        for number, match in enumerate(found):
            end = found[number + 1].start() if number + 1 < len(found) else len(line)
            value = _ANY_LABEL.split(line[match.end() : end], maxsplit=1)[0].strip()
            if not value and match.end() == len(line):
                value = _value_below(lines, index)
            if _field_name(match) == "cycle_code":
                # un codice: la prima parola, con almeno una cifra
                value = value.split(" ")[0] if re.search(r"\d", value.split(" ")[0]) else ""
            if value and not _EQUALS.match(value):
                fields.setdefault(_field_name(match), value)
        labels = list(_LABEL_ONLY.finditer(line))
        if found or len(labels) < 2 or _LABEL_ONLY.sub("", line).strip():
            continue
        below = next((item for item in lines[index + 1 :] if item.strip()), "")
        for number, match in enumerate(labels):
            end = labels[number + 1].start() if number + 1 < len(labels) else len(below)
            value = below[match.start() : end].strip()
            if value:
                fields.setdefault(_field_name(match), value)
    return fields


def _value_below(lines: list[str], index: int) -> str:
    """Il valore scritto da solo nella riga sotto l'etichetta; vuoto se sotto c'è un'altra
    etichetta."""
    below = next((item.strip() for item in lines[index + 1 :] if item.strip()), "")
    return "" if re.search(r"(?:\.{2,}|:)(?:\s|$)", below) else below


def _fields_by_shape(page_text: str) -> dict[str, str]:
    """MG203: codice del ciclo e nota riconosciuti dalla forma del codice, senza etichetta.
    Solo sopra la tabella delle operazioni: la pagina delle modifiche cita altri codici."""
    if _TABLE_HEAD.search(page_text.translate(_STAR_GLYPHS)) is None:
        return {}
    fields: dict[str, str] = {}
    for line in _header_lines(page_text):
        if (code := _CYCLE_SHAPE.search(line)) is not None:
            fields.setdefault("cycle_code", code[0])
        if (cited := _REFERENCE.search(line)) is not None:
            fields.setdefault("note", line[cited.start() :].strip())
    return fields


def _repair_and_note(value: str) -> tuple[str, str | None]:
    """«B1   72-00-00 REPAIR 001» → riparazione e nota (il resto della riga)."""
    repair, _, note = value.partition(" ")
    return repair, note.strip() or None


def page_repair_note(page_text: str) -> tuple[str, str | None] | None:
    """La riparazione della testata della pagina e la nota accanto: come nella PVRM320, poi
    scritta in un altro modo (MG196)."""
    if (match := _PAGE_REPAIR_NOTE.search(page_text)) is not None:
        return match["repair"], match["note"]
    if (value := loose_header(page_text).get("repair_code")) is not None:
        return _repair_and_note(value)
    return None


def note_task(note: str | None) -> str | None:
    """Il task citato nella nota della testata, nella forma dei task del ciclo
    (`72-00-00 REPAIR 001`, `72-00-00-200-801`), oppure la sola sezione (`72-00-00`)."""
    match = _TASK_NOTE.search(note or "")
    if match is None:
        return None
    if match["full"]:
        return match["section"] + match["full"]
    if match["kind"]:
        return f"{match['section']} {match['kind'].upper()} {match['number']}"
    return match["section"]


def operation_type(note: str | None) -> str | None:
    """Il tipo di lavoro scritto nella nota in testata, come la v1 lo mostra in alto: la nota
    senza i task e senza la richiesta dei DR («BLENDING 72-00-00-200-801» → «BLENDING»).
    Senza testo: None."""
    text = _REQUEST.sub(" ", _TASK_NOTE.sub(" ", note or ""))
    text = " ".join(text.split()).strip(" -,:;/")
    return text if re.search(r"[A-Za-z]{2}", text) else None


def note_row_sources(operations: list[Operation]) -> list[Source]:
    """MG113: le fonti scritte nella riga NOTE, una per manuale e riparazione, con il task
    accanto (la prima volta che compare: l'inglese ripete l'italiano)."""
    found: dict[tuple[str, str], Source] = {}
    for operation in operations:
        if not operation.note_row:
            continue
        text = operation.operation_description
        matches = [*_NOTE_PAIR.finditer(text), *_NOTE_PAIR_AFTER.finditer(text)]
        for match in sorted(matches, key=lambda item: item.start()):
            manual = "".join(match["manual"].split())
            key = (normalize_code(operation.repair_code or ""), normalize_code(manual))
            if key not in found:
                found[key] = Source(
                    manual=manual,
                    task=note_task(match["rest"]),
                    repair_code=operation.repair_code,
                )
    return list(found.values())


# segnaposto tra le parti della descrizione (la riga di asterischi tra italiano e inglese)
_SECTION = "\x00"


@dataclass
class _Op:
    """Un'operazione mentre si legge (o un blocco di righe ancora senza numero)."""

    number: str
    page: int
    tag: str | None = None
    # targhe diverse dalla prima scritte sulla riga del numero nelle pagine dopo (H19)
    other_tags: list[str] = field(default_factory=list)
    text: list[str] = field(default_factory=list)
    sheet: str | None = None
    sp_orig: str | None = None
    sp_orig_class: str | None = None
    sp_fiat: str | None = None
    repair: str | None = None
    # la riga SCHEDA c'è ma il codice è vuoto
    sheet_row_empty: bool = False
    sheet_date: date | None = None

    def take_codes(self, line: str) -> None:
        """Codici SP.ORIG. e SP.FIAT della riga, se ci sono (il primo trovato resta)."""
        for match in _SP_CODE.finditer(line):
            if match["kind"] == "ORIG":
                if self.sp_orig is None:
                    self.sp_orig, self.sp_orig_class = match["code"], match["grade"]
            else:
                self.sp_fiat = self.sp_fiat or match["code"]

    def take_sheet(self, code: str) -> None:
        """La riga SCHEDA: il codice (il primo trovato resta) o il fatto che è vuota."""
        self.sheet = self.sheet or code or None
        self.sheet_row_empty = self.sheet_row_empty or not code

    def take_tag(self, tag: str) -> None:
        """La targa sulla riga del numero; quelle diverse dalla prima si tengono a parte."""
        if self.tag is None:
            self.tag = tag
        elif normalize_code(tag) != normalize_code(self.tag) and tag not in self.other_tags:
            self.other_tags.append(tag)

    def absorb(self, other: "_Op") -> None:
        """Prende testo, scheda e codici di un blocco senza numero (scheda e codici: il primo
        trovato resta)."""
        self.text.extend(other.text)
        self.sheet = self.sheet or other.sheet
        self.sheet_row_empty = self.sheet_row_empty or other.sheet_row_empty
        if self.sp_orig is None:
            self.sp_orig, self.sp_orig_class = other.sp_orig, other.sp_orig_class
        self.sp_fiat = self.sp_fiat or other.sp_fiat


def _section_near(text: str, start: int, end: int) -> str | None:
    """Il punto citato subito dopo il codice o subito prima della sua sigla, se c'è."""
    found = _SECTION_AFTER.match(text[end : end + 40]) or _SECTION_BEFORE.search(
        text[max(start - 40, 0) : start]
    )
    return " ".join(found[1].split()) if found else None


def is_pvrm320_report(pdf: PdfDocument) -> bool:
    """La stampa ha il layout PVRM320 a colonne TARGA / NUM. OPER.

    Anche la PVRM340: stesse colonne, cambia solo la parte in alto (detto dall'utente). Si
    riconosce dal nome del programma o, se la testata non lo scrive, dalla riga dei titoli della
    tabella (MG196).
    """
    text = pdf.text
    return bool(
        (
            re.search(r"PVRM3[24]0", text, re.IGNORECASE)
            or _COMBINED.search(text)
            # MG196: la testata può non scrivere il programma; la tabella è la stessa
            or _TABLE_HEAD.search(text.translate(_STAR_GLYPHS))
        )
        and _TABLE_HEAD_2.search(text)
        and re.search(r"\bTARGA\b", text)
    )


def _right(raw: str, times: bool = False) -> str:
    if times and not _STAR_RULE.match(raw.strip()):
        raw = _TIMES_COLUMNS.sub(lambda m: m["text"], _TIMES.sub("", raw).strip())
        return raw if _HEADING.match(raw) else _TRAILING_STAR.sub("", raw, count=1).strip()
    return _TRAILING_STAR.sub("", raw, count=1).strip()


_HAS_WORD = re.compile(r"[^\W_]")
_FRAME = re.compile(r"^[\s*]+|[\s*]+$")
# asterisco da solo in mezzo alla riga: cornice di un riquadro finita sulla stessa riga
_LONE_STAR = re.compile(r"(?:^|\s)\*(?=\s|$)")


def _without_banner(text: str) -> str:
    """La riga senza la scritta «CONTINUA ALLA PAGINA SEGUENTE» (o «CONTINUAZIONE DALLA PAGINA
    PRECEDENTE») e quello che la segue. MG77 (27-11 notte): la scritta sta nella colonna di
    destra, e prima si buttava tutta la riga, anche la descrizione scritta a sinistra (298bc28e
    035: la riga cambiata «COLLAUDO VISIVO DELLE AREE RACCORDATE» non arrivava ai controlli)."""
    banner = _CONTINUED_FROM.search(text) or _CONTINUES_ON.search(text)
    if banner is None:
        return text
    return re.sub(r"[\s*]+$", "", text[: banner.start()])


def _add_text(op: _Op, text: str) -> None:
    """Aggiunge una riga al testo dell'operazione, ripulita: la riga di asterischi diventa il
    segnaposto tra le lingue, i codici SP vanno nei loro campi, attrezzature e date si saltano."""
    # i puntini sono campi da compilare a mano: si tolgono, il resto della riga (che può
    # contenere limiti e valori) resta nella descrizione
    text = " ".join(_FILL_IN.sub(" ", _without_banner(text)).split())
    if _STAR_RULE.match(text):
        if op.text and op.text[-1] != _SECTION:
            op.text.append(_SECTION)
        return
    if _SP_LINE.match(text):
        op.take_codes(text)
        return
    if (tail := _SP_TAIL.search(text)) is not None:
        # i codici stanno nella loro colonna, finita sulla stessa riga del testo (27-11 sera),
        # anche su «* ATTREZZATURA PREVISTA *» (3-12): si prendono come task dell'operazione e
        # non entrano nella descrizione
        op.take_codes(text[tail.start() :])
        text = text[: tail.start()]
    text = _HEADING_DT.sub("", text)
    if (
        not _HAS_WORD.search(text)  # trattini, «/ .» e altri segni senza lettere né cifre
        or _DT.match(text)
        or _TOOLING_HEADER.match(text)
        or _TOOLING_CODE.match(text)
    ):
        return
    if _HEADING.match(text):
        # un titolo tra asterischi resta com'è: anche con un asterisco solo per parte
        # («* XXXX XXXXXX *», stampa EJ200 del 28-11), che altrimenti perderebbe gli asterischi
        # come una cornice e non si riconoscerebbe più come titolo
        op.text.append(" ".join(text.split()))
        return
    op.text.append(" ".join(_LONE_STAR.sub(" ", text).split()))


# Titolo in un blocco a sé, tra due tratteggi: «***** OPERAZIONE EVENTUALE *****». Riguarda
# l'operazione che viene dopo (stampe MOS vere, 22-11-2026). Dal 28-11 sera anche con un
# asterisco solo per parte: una stampa EJ200 ha «* XXXX XXXXXX *» in fondo alla pagina 2,
# prima del banner «continua», e il parser si fermava («blocco senza numero di operazione»).
_HEADING = re.compile(r"^\*+\s*[^*\s][^*]*\*+$")


def _is_heading(pending: _Op) -> bool:
    lines = [line for line in pending.text if line != _SECTION]
    return (
        bool(lines)
        and not (pending.sheet or pending.sp_orig or pending.sp_fiat)
        and all(_HEADING.match(line) for line in lines)
    )


def _no_orphan(pending: _Op) -> None:
    """Testo o scheda senza un numero di operazione a cui attaccarli: il layout non è quello
    atteso. Meglio fermarsi (e lasciare il passo all'estrattore di riserva) che perdere righe."""
    if pending.text or pending.sheet:
        first = next((line for line in pending.text if line != _SECTION), None)
        start = f" (comincia con «{first[:60]}»)" if first else f" (scheda {pending.sheet})"
        raise ExtractionError(
            f"Stampa PVRM320, pagina {pending.page}: blocco senza numero di operazione{start}."
        )


def _truncated(operations: dict[str, _Op], page: int, continuing: _Op | None) -> list[_Op]:
    """Operazioni cominciate su questa pagina e rimaste a metà: hanno testo ma non ancora la
    parte dopo il separatore (l'inglese) e non sono quella che continua alla pagina dopo.
    Stampe DR vere: la riga NOTE a pagina 2 («… FORNISCE LE»), l'op. 050 a pagina 5
    («… A TAMPONE DELLE»); il loro seguito, scheda compresa, sta dopo il banner."""
    return [
        op
        for op in operations.values()
        if op.page == page and op is not continuing and op.text and _SECTION not in op.text
    ]


def _sheet_date(text: str) -> date | None:
    """La data della riga «D.T. gg-mm-aa»; None se la riga è altro o la data non esiste."""
    match = _DT_DATE.search(text)
    if match is None:
        return None
    try:
        return date(2000 + int(match[3]), int(match[2]), int(match[1]))
    except ValueError:
        return None


def _has_content(op: _Op) -> bool:
    return bool(op.text or op.sheet or op.sp_orig or op.sp_fiat)


def _settle(pending: _Op, after_banner: bool, candidates: list[_Op]) -> None:
    """Blocco senza numero: dopo il banner va all'unica operazione rimasta a metà; altrimenti
    è un errore (nessuna supposizione se i candidati sono zero o più di uno)."""
    if after_banner and _has_content(pending) and len(candidates) == 1:
        candidates[0].absorb(pending)
        return
    _no_orphan(pending)


def _description(op: _Op) -> str:
    sections: list[list[str]] = [[]]
    for item in op.text:
        if item == _SECTION:
            sections.append([])
        else:
            sections[-1].append(item)
    return LANGUAGE_SEPARATOR.join(" ".join(lines) for lines in sections if lines)


def footer_oems(pdf: PdfDocument) -> list[str]:
    """Il codice OEM scritto nel piè di pagina, una volta per valore: da qui viene il manuale
    delle fonti dei cicli civili."""
    found: list[str] = []
    for page in pdf.pages:
        _, footer = _body(page.text)
        if footer is not None and (m := _FOOTER.match(footer)) is not None:
            found.append(m["oem"])
    return list(dict.fromkeys(found))


def _footer_rows(page_text: str) -> list[tuple[str, str]]:
    """(riparazione, OEM) di tutte le righe «RIP: … OEM: …»: possono essere più di una."""
    return [
        (match["repair"], match["oem"])
        for line in page_text.translate(_STAR_GLYPHS).splitlines()
        if (match := _FOOTER.match(line)) is not None
    ]


def _second_oems(pdf: PdfDocument, sources: list[Source]) -> list[Source]:
    """MG211: i manuali del piè di pagina oltre al primo di ogni riparazione, se non sono già
    tra le fonti. «SA/SD/STO» non è un manuale, e nemmeno una sigla senza cifre (MG212)."""
    seen = {normalize_code(source.manual) for source in sources}
    found: list[Source] = []
    for page in pdf.pages:
        for repair, oem in _footer_rows(page.text):
            if "/" in oem or normalize_code(oem) in seen or not re.search(r"\d", oem):
                continue
            seen.add(normalize_code(oem))
            found.append(Source(manual=oem, repair_code=repair, second=True))
    return found


def _task_modules(description: str, known: list[str]) -> list[str]:
    """MG258: i data module della voce «Task» sotto l'operazione, se non ci sono già."""
    seen = {normalize_code(code).replace("-", "") for code in known}
    found: list[str] = []
    for match in _OPERATION_TASK.finditer(description):
        for code in _TASK_MODULE.findall(match["codes"]):
            plain = normalize_code(code).replace("-", "")
            if re.search(r"\d", plain[2:]) and plain not in seen:
                seen.add(plain)
                found.append(code.upper())
    return found


def _operation_oems(operations: list[Operation], sources: list[Source]) -> list[Source]:
    """MG258: la «Fonte OEM» scritta sotto un'operazione, se non è già tra le fonti."""
    seen = {normalize_code(source.manual) for source in sources}
    found: list[Source] = []
    for operation in operations:
        for match in _OPERATION_OEM.finditer(operation.operation_description):
            if normalize_code(match["oem"]) not in seen:
                seen.add(normalize_code(match["oem"]))
                found.append(Source(manual=match["oem"].upper(), repair_code=operation.repair_code))
    return found


def _body(page_text: str) -> tuple[list[str], str | None]:
    """Righe della tabella (senza testata) e riga del piè con l'OEM, se la pagina ne ha una."""
    lines = page_text.translate(_STAR_GLYPHS).splitlines()
    if _COMBINED.search(page_text):
        # MG120: nel ciclo combinato le operazioni si chiudono con una riga di «=»
        lines = ["-" * 20 if _EQUALS.match(line) else line for line in lines]
    start = next((i for i, line in enumerate(lines) if _TABLE_HEAD_2.search(line)), None)
    if start is None:
        return [], None
    body: list[str] = []
    footer: str | None = None
    for line in lines[start + 1 :]:
        if _FOOTER.match(line):
            footer = line
            break
        body.append(line)
    # la riga vuota della tabella (solo asterischi) e il tratteggio subito dopo l'intestazione
    # non chiudono nessuna operazione: quella che continua dalla pagina prima resta aperta
    while body and (not body[0].strip("* \t") or _DASHES.match(body[0])):
        body.pop(0)
    return body, footer


def _table_titles(page_text: str) -> list[str]:
    """Le righe dei titoli della tabella («TARGA * NUM. * …»)."""
    lines = page_text.translate(_STAR_GLYPHS).splitlines()
    return [line for line in lines if _TABLE_HEAD.search(line) or _TABLE_HEAD_2.search(line)]


def page_structure(page_text: str) -> list[str]:
    """Come il parser vede ogni riga della tabella di una pagina, senza il testo: tipo di riga,
    numero di operazione, se c'è una targa o una scheda, prima parola e numero di parole del
    testo. Serve a capire un errore di layout da una foto senza far vedere il documento."""
    body, footer = _body(page_text)
    if not body and footer is None:
        return ["(pagina senza intestazione C.RESP: non è una pagina della tabella)"]
    shapes: list[str] = []
    for raw in body:
        line = raw.rstrip()
        if not line.strip():
            kind = "vuota"
        elif _EQUALS.match(line):
            kind = "riga di ="
        elif _DASHES.match(line):
            kind = "TRATTEGGIO (chiude l'operazione)"
        elif PAGE_END_BANNER.search(line):
            kind = "BANNER «continua»"
        elif (match := _ROW.match(line)) is None:
            if _SHEET_LINE.match(line):
                kind = "riga SCHEDA fuori tabella"
            elif _SP_LINE.match(line.strip()):
                kind = "riga SP fuori tabella"
            else:
                kind = f"fuori tabella, {len(line.split())} parole"
        else:
            left = match["left"].strip()
            text = _right(match["right"])
            words = text.split()
            parts = [f"op {match['num']}" if match["num"] else "senza numero"]
            if _SHEET.match(left):
                parts.append("scheda")
            elif left:
                parts.append("colonna sinistra piena")
            if _CONTINUED_FROM.search(text):
                parts.append("«continuazione dalla pagina precedente»")
            elif _CONTINUES_ON.search(text):
                parts.append("«continua alla pagina seguente»")
            elif _STAR_RULE.match(" ".join(words)):
                parts.append("riga di asterischi")
            elif words:
                parts.append(f"testo «{words[0][:20]}» + {len(words) - 1} parole")
            kind = ", ".join(parts)
        shapes.append(kind)
    if footer is not None:
        shapes.append("piè di pagina (RIP/OEM)")
    return shapes


def _header_fields(pdf: PdfDocument) -> dict[str, str]:
    """I campi della testata PVRM320, il primo valore trovato per ognuno: codice e descrizione del
    ciclo, motore (`model` nel ciclo combinato), riparazione e nota."""
    fields: dict[str, str] = {}
    patterns = {
        "cycle_code": re.compile(r"^\s*CICLO\s*:\s*(\S+)"),
        "cycle_description": re.compile(r"DESCR\.CICLO\s*:\s*(\S.*?)\s*$"),
        "engine_model": re.compile(r"PROGETTO\.*\s*:?\s+([^:\s].*?)\s*$"),
        # MG120: il ciclo combinato scrive il motore dopo MODELLO (poi, staccato, altro)
        "model": re.compile(r"^\s*MODELLO\.*\s+(\S+(?: \S+)*)"),
    }
    repair = re.compile(r"RIPARAZIONE\s*:\s*(?P<repair>\S+)(?:\s+(?P<note>\S.*?))?\s*$")
    for page in pdf.pages:
        lines = page.text.splitlines()
        for index, line in enumerate(lines):
            for key, pattern in patterns.items():
                if key not in fields and (m := pattern.search(line)) is not None:
                    # MG203: senza i due punti davanti e senza l'etichetta dopo, sulla stessa riga
                    value = m[1].lstrip(": ")
                    if (after := _LOOSE_FIELD.search(value)) is not None:
                        value = value[: after.start()].strip()
                    value = _LAST_FIELDS.sub("", value)
                    if value:
                        fields[key] = value
            if "repair_code" not in fields and (m := repair.search(line)) is not None:
                fields["repair_code"] = m["repair"]
                if m["note"]:
                    fields["note"] = m["note"]
            if "note" not in fields and re.search(r"NOTE\.+\s*$", line):
                # MG203: con la nota vuota sotto c'è già l'etichetta dopo («RIPARAZIONE : C2»)
                following = _value_below(lines[: index + 2], index)
                if following and not _EQUALS.match(following):
                    fields["note"] = following
    return fields


def _fill_from_loose_header(
    head: dict[str, str], pdf: PdfDocument, repair_oems: dict[str, str]
) -> None:
    """MG196: i campi rimasti vuoti dalla testata scritta in un altro modo (PVRM340); la
    riparazione, se manca anche lì, dal piè di pagina; EJ200 se la testata lo scrive."""
    for page in pdf.pages:
        for key, value in loose_header(page.text).items():
            if key == "repair_code" and "repair_code" not in head:
                head["repair_code"], note = _repair_and_note(value)
                if note:
                    head.setdefault("note", note)
            elif key != "repair_code":
                head.setdefault(key, value)
    for page in pdf.pages:
        for key, value in _fields_by_shape(page.text).items():
            head.setdefault(key, value)
    if "repair_code" not in head and repair_oems:
        head["repair_code"] = next(iter(repair_oems))
    if "engine_model" not in head and any(
        "EJ200" in normalize_code(" ".join(_header_lines(page.text))) for page in pdf.pages
    ):
        head["engine_model"] = "EJ200"
    if "engine_model" not in head and _MILITARY_CODE.match(head.get("cycle_code") or ""):
        head["engine_model"] = "EJ200"  # MG205: dal codice del ciclo


class _TableReader:
    """Legge le operazioni dalla tabella, pagina dopo pagina (`read_page`), nell'ordine della
    stampa. Il risultato sta in `operations`, per numero.

    Le righe senza un numero di operazione stanno in `_pending` finché non si sa di chi sono:
    dell'operazione che comincia sotto, di quella rimasta aperta o di nessuna (allora è un
    errore: nessuna riga si perde in silenzio)."""

    def __init__(self) -> None:
        self.operations: dict[str, _Op] = {}
        # Operazione ancora aperta (nessuna riga tratteggiata dopo) alla fine della pagina prima:
        # le righe senza numero in cima alla pagina dopo sono sue, con o senza il marcatore.
        self._carry: _Op | None = None
        # titoli («***** OPERAZIONE EVENTUALE *****») in attesa della prossima operazione
        self._heading: list[str] = []

    def read_page(self, page: PdfPage, body: list[str], repair: str | None) -> None:
        """Le righe `body` della tabella di una pagina; `repair` è la riparazione in testata."""
        self._page, self._repair = page, repair
        self._times = any(_TIMES_LAYOUT.search(line) for line in _table_titles(page.text))
        self._current = self._carry
        self._pending = _Op("", page.number)
        # operazione che la pagina dichiara di continuare ("CONTINUA ALLA PAGINA SEGUENTE"):
        # resta aperta anche se dopo c'è il tratteggio di fine pagina
        self._continuing: _Op | None = None
        self._after_banner = False
        # MG241: «continuazione dalla pagina precedente» e subito il tratteggio: il blocco senza
        # numero che viene dopo è il seguito dell'operazione della pagina prima
        self._just_continued = False
        self._resumed: _Op | None = None
        # la data del DT sta sopra il numero dell'operazione: aspetta la prossima
        self._next_date: date | None = None
        for raw in body:
            line = raw.rstrip()
            if not line.strip() or _EQUALS.match(line):
                continue
            if _DASHES.match(line):
                self._close_operation()
            elif PAGE_END_BANNER.search(line):
                self._close_before_banner()
            elif (match := _ROW.match(line)) is None:
                self._read_loose_line(line)
            else:
                self._read_row(match)
        if self._place_pending():
            # nessun tratteggio: può continuare ancora
            self._current = self._current or self._resumed
        self._carry = self._current if self._current is not None else self._continuing

    def _close_operation(self) -> None:
        """Il tratteggio: l'operazione in corso è finita."""
        if self._just_continued:
            self._resumed, self._just_continued = self._current, False
        if self._place_pending():
            self._resumed = None
        self._current, self._next_date = None, None
        self._pending = _Op("", self._page.number)

    def _close_before_banner(self) -> None:
        """Il banner di fine pagina: quello che viene dopo è il seguito di un'operazione."""
        if not self._hold_heading():
            _no_orphan(self._pending)
        self._pending, self._after_banner = _Op("", self._page.number), True

    def _hold_heading(self) -> bool:
        """Un blocco fatto solo di titoli si tiene per la prossima operazione."""
        if not _is_heading(self._pending):
            return False
        self._heading.extend(line for line in self._pending.text if line != _SECTION)
        return True

    def _place_pending(self) -> bool:
        """Dà il blocco senza numero a chi spetta. True se va all'operazione ripresa dalla pagina
        prima; se non è di nessuno l'estrazione si ferma con un errore."""
        if self._hold_heading():
            return False
        if self._resumed is not None and _has_content(self._pending):
            self._resumed.absorb(self._pending)
            return True
        halves = _truncated(self.operations, self._page.number, self._continuing)
        _settle(self._pending, self._after_banner, halves)
        return False

    def _read_loose_line(self, line: str) -> None:
        """Una riga fuori dalle colonne: scheda, codici SP o testo che ha perso gli asterischi."""
        current = self._current
        if (sheet := _SHEET_LINE.match(line)) is not None:
            target = current if current is not None else self._pending
            target.take_sheet(sheet["code"])
            target.take_codes(line)
        elif current is None:
            return
        elif _SP_LINE.match(line):
            current.take_codes(line)
        elif (shifted := _SHIFTED.match(line)) is not None:
            _add_text(current, shifted["text"])
        elif self._page.reordered:
            # stampa modificata a mano: la riga toccata può aver perso le colonne
            # TARGA e NUM. OPER, ma sulla pagina sta dentro l'operazione in corso
            _add_text(current, _FRAME.sub("", line))

    def _read_row(self, match: re.Match[str]) -> None:
        """Una riga della tabella: colonna sinistra (targa o scheda), numero, testo."""
        left, number = match["left"].strip(), match["num"]
        text = _right(match["right"], self._times)
        if _CONTINUED_FROM.search(text):
            self._just_continued = True
            return
        if left or text.strip() or number:
            self._just_continued = False
        if _CONTINUES_ON.search(text):
            self._continuing = self._current or self._resumed or self._continuing
        self._next_date = _sheet_date(text) or self._next_date
        if number:
            self._open_operation(number)
        target = self._current if self._current is not None else self._pending
        if match["origin_repair"]:
            target.repair = target.repair or match["origin_repair"]
        if (sheet := _SHEET.match(left)) is not None:
            target.take_sheet(sheet["code"].strip())
        elif left and number:
            # la targa sta sulla riga del numero; sotto c'è il centro responsabile, che non è
            # una macchina e non deve mai finire nel controllo delle macchine attive
            target.take_tag(left)
        _add_text(target, text)

    def _open_operation(self, number: str) -> None:
        """Comincia (o continua, se il numero c'è già) un'operazione: prende la data del DT, i
        titoli e il blocco senza numero scritti sopra."""
        current = self.operations.setdefault(
            number, _Op(number, self._page.number, repair=self._repair)
        )
        current.sheet_date = current.sheet_date or self._next_date
        current.text.extend(self._heading)
        current.absorb(self._pending)
        self._heading.clear()
        self._current, self._resumed, self._next_date = current, None, None
        self._pending = _Op("", self._page.number)


def _operation(op: _Op, cycle_repair: str | None, *, ej200: bool) -> Operation:
    """L'operazione del ciclo da quella letta in tabella, con i task e i codici che cita."""
    description = _description(op)
    process_sheet: ProcessSheet | None = None
    if op.sheet:
        fields = {"sp_orig": op.sp_orig, "class": op.sp_orig_class}
        process_sheet = ProcessSheet.model_validate(
            {"code": op.sheet, **{key: value for key, value in fields.items() if value}}
        )
    tasks = [" ".join(t.upper().replace(",", " ").split()) for t in _TASK.findall(description)]
    if ej200:
        # EJ200: i codici del data-module (SP.ORIG., SP.FIAT) si verificano come i task
        # code, come nel servizio precedente.
        tasks += [code for code in (op.sp_orig, op.sp_fiat) if code]
        tasks += _task_modules(description, tasks)
    else:
        tasks += _FULL_TASK_IN_TEXT.findall(description)
        if op.sp_orig and not op.sheet and not op.sheet_row_empty:
            # come la v1: lo SP.ORIG. senza scheda è il task citato dall'operazione
            # (con la scheda è il task della scheda)
            tasks.append(op.sp_orig)
    is_note = (op.tag or "").upper() == "NOTE"
    return Operation(
        operation_number=op.number,
        operation_description=description,
        repair_code=op.repair or cycle_repair,
        machine_tag=None if is_note else op.tag or None,
        task_codes=list(dict.fromkeys(tasks)),
        process_sheet=process_sheet,
        page=op.page,
        original_task=op.sp_orig,
        other_machine_tags=[t for t in op.other_tags if t.upper() != "NOTE"],
        note_row=is_note,
        sheet_row_empty=op.sheet_row_empty and not op.sheet,
        technical_sheet_date=op.sheet_date,
    )


def _repair_sources(
    repairs: list[tuple[str | None, str | None]],
    pairs: list[Source],
    repair_oems: dict[str, str],
    oem: str | None,
) -> tuple[list[Source], dict[str, str]]:
    """Le fonti della testata, una per riparazione, e il task della testata di ognuna.

    Ogni pagina ha in testata la sua riparazione e, nella colonna NOTE, il task del manuale per
    quella riparazione (`repairs`: riparazione e nota). Con le coppie manuale-task della riga
    NOTE (`pairs`) le fonti sono quelle (come la v1), più il manuale del piè di pagina
    (`repair_oems`, o `oem`) se non c'è già; il task della testata resta a parte (MG36)."""
    sources: list[Source] = []
    header_tasks: dict[str, str] = {}
    for repair_code, note in repairs:
        if (header_task := note_task(note)) is not None:
            header_tasks[repair_code or ""] = header_task
        manual = repair_oems.get(repair_code or "") or oem
        wanted = normalize_code(repair_code or "")
        mine = [pair for pair in pairs if normalize_code(pair.repair_code or "") == wanted]
        sources.extend(mine)
        if not manual or "/" in manual:
            continue
        if not mine:
            sources.append(Source(manual=manual, task=header_task, repair_code=repair_code))
        elif normalize_code(manual) not in {normalize_code(pair.manual) for pair in mine}:
            sources.append(Source(manual=manual, repair_code=repair_code))
    sources.extend(pair for pair in pairs if pair not in sources)
    return sources, header_tasks


def _cited_references(operations: list[Operation], notes: str) -> list[Source]:
    """Le RDR, RN ed EF citate nel testo delle operazioni, con il punto scritto vicino.
    MG201: la testata (`notes`) cita il documento con la issue («EF000A0000-05») e l'operazione
    senza: vale quello della testata, se no la issue si perde."""
    with_issue: dict[str, str] = {}
    for match in _REFERENCE.finditer(notes):
        code = match[1] or match[2]
        if without_issue(code) != normalize_code(code):
            with_issue.setdefault(without_issue(code), code)
    text = " ".join(op.operation_description for op in operations)
    cited: dict[str, str | None] = {}
    for match in _REFERENCE.finditer(text):
        code = match[1] or match[2]
        code = with_issue.get(normalize_code(code), code)
        cited[code] = cited.get(code) or _section_near(text, match.start(), match.end())
    return [Source(manual=code, section=section) for code, section in cited.items()]


def parse_pvrm320_report(pdf: PdfDocument) -> Cycle:
    """Legge la stampa PVRM320 (e PVRM340) a colonne: testata, fonti e operazioni.
    `ExtractionError` se il PDF ha un altro layout o una riga che non si sa a chi dare."""
    if not is_pvrm320_report(pdf):
        raise ExtractionError("Il PDF non ha il layout PVRM320 a colonne TARGA / NUM. OPER.")
    table = _TableReader()
    oem: str | None = None
    # per ogni riparazione (in ordine): la nota della testata e il manuale del piè di pagina
    repair_notes: dict[str, str | None] = {}
    repair_oems: dict[str, str] = {}
    for page in pdf.pages:
        body, footer = _body(page.text)
        if footer is not None and (m := _FOOTER.match(footer)) is not None:
            oem = oem or m["oem"]
            repair_oems.setdefault(m["repair"], m["oem"])
        header = page_repair_note(page.text)
        if header is not None and not repair_notes.get(header[0]):
            repair_notes[header[0]] = header[1]
        written = _PAGE_REPAIR.search(page.text)
        table.read_page(page, body, written["repair"] if written else header and header[0])
    if not table.operations:
        raise ExtractionError("Nessuna operazione trovata nella stampa PVRM320.")

    head = _header_fields(pdf)
    if model := head.pop("model", ""):
        head.setdefault("engine_model", model)
    _fill_from_loose_header(head, pdf, repair_oems)
    repair_code, note = head.get("repair_code"), head.get("note")
    ej200 = "EJ200" in normalize_code(head.get("engine_model") or "")
    operations = [_operation(op, repair_code, ej200=ej200) for op in table.operations.values()]

    # la riparazione in testata al ciclo, se la sua pagina non ha una nota, prende la prima letta
    repairs: list[tuple[str | None, str | None]] = [
        (code, text or (note if code == repair_code else None))
        for code, text in (repair_notes.items() or [(repair_code, note)])
    ]
    # MG113: le coppie manuale-task della riga NOTE ci sono solo nei cicli civili
    pairs = [] if ej200 else note_row_sources(operations)
    sources, header_tasks = _repair_sources(repairs, pairs, repair_oems, oem)
    if ej200:
        sources.extend(_second_oems(pdf, sources))
        sources.extend(_operation_oems(operations, sources))
    notes = " ".join(text for text in [note, *repair_notes.values()] if text)
    sources.extend(_cited_references(operations, notes))
    return Cycle(
        cycle_code=head.get("cycle_code"),
        cycle_description=head.get("cycle_description"),
        engine_model=head.get("engine_model"),
        repair_code=repair_code,
        operation_type=operation_type(note),
        sources=sources,
        operations=operations,
        header_tasks=header_tasks,
        part_numbers=list(
            dict.fromkeys(m["value"] for page in pdf.pages for m in _DRAWING.finditer(page.text))
        ),
    )
