"""Stampa modificata a mano: le righe toccate finiscono in fondo al PDF, ma sulla pagina stanno
al loro posto. La lettura le rimette nell'ordine in cui si vedono."""

from pathlib import Path

from pdf_factory import build_pdf, build_positioned_pdf
from pvrm320_report_fixtures import civil_pages

from cycle_validation.config import FileLimits
from cycle_validation.extract.pvrm320 import parse_pvrm320
from cycle_validation.ingest.pdf import read_pdf_bytes, visual_rows

LIMITS = FileLimits(require_pdf_header=True, min_chars=10)


def _pieces(text: str) -> list[tuple[int, int, str]]:
    return [(row, 0, line) for row, line in enumerate(text.split("\n"))]


def _edited(text: str, word: str) -> list[tuple[int, int, str]]:
    """Come una modifica a mano: la riga con `word` e le tre dopo vanno in fondo al PDF, e la
    riga con `word` è spezzata in due (colonne a sinistra al loro posto, testo in fondo)."""
    lines = text.split("\n")
    at = next(index for index, line in enumerate(lines) if word in line)
    row = lines[at]
    cut = row.index("*", row.index("*") + 1) + 1
    moved = [(index, 0, lines[index]) for index in range(at + 1, at + 4)]
    kept = [piece for piece in _pieces(text) if not at <= piece[0] < at + 4]
    return [*kept, (at, 0, row[:cut]), *moved, (at, cut, row[cut:])]


def test_a_print_in_order_is_left_as_it_is() -> None:
    pages = civil_pages()
    pdf = read_pdf_bytes(build_positioned_pdf([_pieces(p) for p in pages]), "c.pdf", LIMITS)
    assert not any(page.reordered for page in pdf.pages)


def test_an_edited_print_is_read_in_the_order_of_the_page() -> None:
    pages = civil_pages()
    clean = read_pdf_bytes(build_positioned_pdf([_pieces(p) for p in pages]), "c.pdf", LIMITS)
    edited_pages = [_edited(pages[1], "RITIRO"), *(_pieces(p) for p in pages[2:])]
    edited = read_pdf_bytes(
        build_positioned_pdf([_pieces(pages[0]), *edited_pages]), "e.pdf", LIMITS
    )
    assert [page.reordered for page in edited.pages] == [False, True] + [False] * (len(pages) - 2)
    assert parse_pvrm320(edited) == parse_pvrm320(clean)


def test_leggi_says_which_pages_were_put_back_in_order(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from cycle_validation import cli

    pages = civil_pages()
    printed = tmp_path / "e.pdf"
    printed.write_bytes(build_positioned_pdf([_pieces(pages[0]), _edited(pages[1], "RITIRO")]))
    result = CliRunner().invoke(cli.app, ["leggi", str(printed)])
    assert result.exit_code == 0, result.output
    assert "  pagine rimesse nell'ordine della pagina: 2" in result.output.splitlines()


def test_an_edited_row_without_the_table_columns_stays_in_its_operation() -> None:
    pages = civil_pages()
    lines = pages[1].split("\n")
    at = next(index for index, line in enumerate(lines) if "PICK UP AND MARK" in line)
    row = lines[at]
    cut = row.index("*", row.index("*") + 1) + 1
    edited = [piece for piece in _pieces(pages[1]) if piece[0] != at] + [(at, cut, row[cut:])]
    pdf = read_pdf_bytes(
        build_positioned_pdf([_pieces(pages[0]), edited, *(_pieces(p) for p in pages[2:])]),
        "e.pdf",
        LIMITS,
    )
    clean = read_pdf_bytes(build_positioned_pdf([_pieces(p) for p in pages]), "c.pdf", LIMITS)
    assert pdf.pages[1].reordered
    assert parse_pvrm320(pdf) == parse_pvrm320(clean)


def test_leggi_breve_with_and_without_reordering(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from cycle_validation import cli

    pages = civil_pages()
    printed = tmp_path / "e.pdf"
    printed.write_bytes(
        build_positioned_pdf(
            [_pieces(pages[0]), _edited(pages[1], "RITIRO"), *(_pieces(p) for p in pages[2:])]
        )
    )
    runner = CliRunner()
    reordered = runner.invoke(cli.app, ["leggi", str(printed), "--breve"]).output.splitlines()
    assert reordered[1] == "  operazioni: 5 · parser: letto · pagine rimesse in ordine: 2"
    plain = runner.invoke(cli.app, ["leggi", str(printed), "--breve", "--senza-riordino"])
    assert plain.output.splitlines()[1].endswith("pagine rimesse in ordine: nessuna")


def test_confronta_shows_what_reordering_changes_in_the_same_print(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from cycle_validation import cli

    pages = civil_pages()
    printed = tmp_path / "e.pdf"
    printed.write_bytes(
        build_positioned_pdf(
            [_pieces(pages[0]), _edited(pages[1], "RITIRO"), *(_pieces(p) for p in pages[2:])]
        )
    )
    same = ["confronta", str(printed), str(printed)]
    runner = CliRunner()
    assert runner.invoke(cli.app, same).output.startswith("operazioni: 5 e 5 · differenze: 0")
    changed = runner.invoke(cli.app, [*same, "--primo-senza-riordino"]).output
    assert "differenze: 0" not in changed.splitlines()[0]


def test_framed_lines_without_columns_lose_the_frame_and_bare_rules_are_dropped() -> None:
    """Stampe DR vere (22-11-2026): righe in cornice di asterischi in fondo al PDF, senza le
    colonne della tabella, e righe di soli trattini."""
    pages = civil_pages()
    lines = pages[1].split("\n")
    at = next(index for index, line in enumerate(lines) if "PICK UP AND MARK" in line)
    cut = lines[at].index("*", lines[at].index("*") + 1) + 1
    extra = [(at, cut, "* BLOW THE PART WITH CLEAN AND DRY AIR. *"), (len(lines) + 2, 0, "/ .")]
    edited = [*_pieces(pages[1]), *extra]
    pdf = read_pdf_bytes(
        build_positioned_pdf([_pieces(pages[0]), edited, *(_pieces(p) for p in pages[2:])]),
        "e.pdf",
        LIMITS,
    )
    assert pdf.pages[1].reordered
    descriptions = [op.operation_description for op in parse_pvrm320(pdf).operations]
    joined = " ".join(descriptions)
    assert "BLOW THE PART WITH CLEAN AND DRY AIR." in joined
    assert "* BLOW" not in joined and "/ ." not in joined


def test_a_hyphen_at_the_end_of_a_line_keeps_the_two_lines() -> None:
    """MG255: PDFium cambia il trattino in fondo alla riga e unisce le due righe: un codice si
    spezzava, e una riga dopo un testo con il trattino non era più l'inizio di un'operazione."""
    text = "Riferimento\nVEDERE RN-XX-136-\n0002 E SEGNO-\n00123 * 030 * CONTROLLO\n------\nfine -\nqui"
    page = read_pdf_bytes(build_pdf([text]), "a.pdf", LIMITS).pages[0]
    assert page.text == text
    assert visual_rows(build_pdf([text]), "a.pdf", 0) == text.split("\n")


def test_a_hyphen_at_the_end_of_a_line_in_a_page_put_in_order() -> None:
    pieces = [(5, 0, "0002 sotto"), (4, 0, "RN-XX-136-"), (1, 0, "prima"), (4, 30, "AB-")]
    page = read_pdf_bytes(build_positioned_pdf([[*pieces, (5, 30, "77")]]), "a.pdf", LIMITS).pages[
        0
    ]
    assert page.reordered
    assert [line.split() for line in page.text.split("\n")] == [
        ["prima"],
        ["RN-XX-136-", "AB-"],
        ["0002", "sotto", "77"],
    ]


def test_a_piece_very_far_away_does_not_fill_the_line_with_spaces() -> None:
    """In un PDF rovinato (24-12) una riga diventava di 148 milioni di spazi: 50 secondi fermi."""
    from pdf_factory import build_positioned_pdf

    data = build_positioned_pdf([[(1, 0, "SOTTO"), (0, 0, "PEZZO"), (0, 90_000, "LONTANO")]])
    (line, _) = visual_rows(data, "a.pdf", 0)
    assert line.split() == ["PEZZO", "LONTANO"] and len(line) < 600
