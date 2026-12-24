"""Una RDR inventata con le pagine e le posizioni del modulo vero: codici, nomi e misure sono finti."""

from pdf_factory import _document, _escape

NUMBER = "EJ11111R"
SD = "S30/00001"
BLEND_DM = "E2-A-11-22-33-01A-650A-D"
ETCH_DM = "E2-A-11-22-33-05A-653A-D"
FPI_DM = "E2-A-11-22-33-06A-351A-D"
RN = "RN-XX-200-0001-05"
RI = "EF111X2222"
STEPS = (
    "Part is acceptable after following repair steps.",
    "",
    f"1) Remove high metal and/or sharp edges, if present, from affected areas i.a.w. S.P. {BLEND_DM}.",
    "",
    f"2) Local FPI of affected areas to {FPI_DM}. No cracks allowed.",
    "",
    f"REMARK: if the component has not been checked for unbalance, as per {RN} - para 1.1 requirement,",
    f"balancing check has to be performed to RI {RI} after above repair steps completion.",
)
DEFECT = (
    "Please, do not defer the task because the module has to be delivered.",
    "",
    f"During execution of blending as per {BLEND_DM}, qt.3 dents in area A7 (ref. {RN})",
    "have been found, probably due to handling.",
    "Please take into account the RDRs EJ22222- EJ33333 decision.",
    "Please assess and advise.",
)
# un punto grigio: per PDFium è un'immagine della pagina
_PICTURE = "q 300 0 0 300 120 300 cm BI /W 1 /H 1 /CS /G /BPC 8 ID \x80 EI Q"

Piece = tuple[float, float, str]


def _page(pieces: list[Piece], picture: bool = False) -> bytes:
    operators = [_PICTURE] if picture else []
    operators += ["BT", "/F1 8 Tf"]
    operators += [f"1 0 0 1 {x} {y} Tm ({_escape(text)}) Tj" for x, y, text in pieces]
    return "\n".join([*operators, "ET"]).encode("latin-1")


def _frame(title: str, page: int, pages: int, number: str) -> list[Piece]:
    return [
        (250, 770, "NATO    UNCLASSIFIED"),
        (470, 770, "RDR Excel Template"),
        (480, 760, "Version: 01.02"),
        (75, 745, "EUROJET"),
        (60, 733, "Re-Use / Deviation"),
        (75, 721, "Report (RDR)"),
        (220, 750, f"RDR No.: {number}"),
        (360, 750, f"Submission No.: {SD}"),
        (340, 730, title),
        (250, 40, "NATO    UNCLASSIFIED"),
        (460, 40, f"Page   {page}   of   {pages}"),
        (200, 25, "Designated: NON-PUBLIC - may release with approval only"),
    ]


def _front(number: str, pages: int, part: str) -> list[Piece]:
    blocks: list[Piece] = []
    for index, top in enumerate((512, 454, 396, 338)):
        first = index == 0
        blocks += [
            (52, top, "Part No.:"),
            (270, top, "Part(s) S/N:"),
            (52, top - 11, "AB12345P07" if first else "N/A"),
            (52, top - 24, "Part description:"),
        ]
        if first:
            blocks += [(165, top - 11, "ZZZ00001"), (225, top - 11, "ZZZ00002")]
            blocks += [(52, top - 34, part)]
    return [
        (190, 770, "NATO classification:   UNCLASSIFIED"),
        (440, 770, "RDR Excel Template"),
        (75, 745, "EUROJET"),
        (60, 715, "Re-Use / Deviation"),
        (75, 700, "Report (RDR)"),
        (180, 748, f"RDR No.:  {number}"),
        (285, 748, "Description of deviation/defect    1  of  5"),
        (180, 735, "Task No.: EJ301XX00001QA"),
        (180, 720, "EJPC Ref. No.:"),
        (190, 702, "Part owner: ZZZ"),
        (285, 702, "Priority:   2"),
        (370, 702, "Maint. level: 3"),
        (195, 665, "Originator:"),
        (255, 665, "SDR:"),
        (315, 665, "Submission No.:"),
        (400, 665, "Date raised:"),
        (197, 653, "UNO"),
        (257, 653, "DUE"),
        (322, 653, SD),
        (402, 653, "01/02/2030"),
        (120, 630, "Name:"),
        (260, 630, "Location:"),
        (110, 618, "Nome Cognome"),
        (245, 618, "ZZ (Luogo - Paese)"),
        (115, 595, "Eng. P/N:"),
        (185, 595, "Eng. S/N:"),
        (330, 600, "Since new"),
        (290, 590, "TFT:   N/A"),
        (115, 577, "EJ200-101"),
        (200, 577, "N/A"),
        (200, 560, "Mod. description:"),
        (330, 560, "Since new"),
        (85, 548, "Mod. P/N:"),
        (135, 548, "Mod. S/N:"),
        (185, 548, "M99 Test Turbine Rotor"),
        (290, 548, "TFT: 1000   :   10"),
        (78, 536, "M99100G002"),
        (135, 536, "M990001"),
        (290, 536, "TRT: 2000   :   20"),
        *blocks,
        (52, 285, "Qty:"),
        (90, 292, "Concessions/repairs already applied to actual"),
        (150, 280, "items:"),
        (55, 268, "1"),
        (150, 268, "NONE"),
        (90, 250, "Deviation from:"),
        (230, 250, "Damage type:"),
        (340, 250, "Cause of deviation/defect:"),
        (97, 238, "Repair Note"),
        (245, 238, "N/A"),
        (350, 238, "Repair condition report"),
        (52, 220, f"Inspected iaw.:   {RN}"),
        (120, 205, "Number of pages required for the description of the deviation/defect:  5"),
        (250, 40, "NATO    UNCLASSIFIED"),
        (460, 40, f"Page   1   of   {pages}"),
    ]


def _questions(number: str, pages: int, marked: str, condition: str) -> list[Piece]:
    return [
        *(
            p
            for p in _frame("Decision of approval nominee    1  of  2", 6, pages, number)
            if p[1] != 750
        ),
        (360, 750, f"Submission No.: {SD}"),
        (215, 712, f"RDR No.: {number.split('R')[0]}"),
        (320, 712, "Part status:  R"),
        (430, 712, "Issue: 01"),
        (215, 700, "Task No.: EJ301XX00001QA"),
        (390, 700, "Total No. pages:   7"),
        (55, 680, "Condition of the part:"),
        (55, 668, condition),
        (55, 650, "Action to prevent recurrence:"),
        (55, 638, "N/A"),
        (55, 600, "Effects on important parameters"),
        (130, 585, "Engine dry mass:  NO"),
        (270, 585, "Maintainability:  NO"),
        (400, 585, "Service Life:  NO"),
        (55, 500, "Category deviation/defect:   3"),
        (215, 500, "Minor"),
        (320, 510, "Record / append RDR in log card:  NO"),
        (320, 494, f"Parts to be marked with RDR No.:  {marked}"),
        (60, 475, "Future arising:  NO"),
        (55, 300, "SDR authority"),
        (70, 285, "Name:  Altro Nome"),
        (400, 295, "Date:"),
    ]


def _lines(lines: tuple[str, ...], top: float = 690) -> list[Piece]:
    return [(55, top - 12 * at, line) for at, line in enumerate(lines) if line]


def rdr_form(
    steps: tuple[str, ...] = STEPS,
    *,
    marked: str = "YES",
    pictures: bool = True,
    number: str = f"{NUMBER}-01",
    part: str = "RING-TEST CATCHER",
    condition: str = "Repair in accordance with existing RI, or instructions provided within this response",
) -> bytes:
    """Le 7 pagine: modulo, difetto, tre foto, domande della decisione, passi di riparazione."""
    title = "Description of deviation/defect    {}  of  5"
    streams = [
        _page(_front(number, 7, part)),
        _page([*_frame(title.format(2), 2, 7, number), *_lines(DEFECT)], pictures),
        *(_page(_frame(title.format(n), n, 7, number), pictures) for n in (3, 4, 5)),
        _page(_questions(number, 7, marked, condition)),
        _page(
            [*_frame("Decision of approval nominee    2  of  2", 7, 7, number), *_lines(steps)],
        ),
    ]
    return _document(streams, "Helvetica")
