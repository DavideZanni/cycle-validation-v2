"""Fabbrica di PDF minimi per i test e per l'esempio sintetico. Nessuna dipendenza esterna."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cycle_validation.domain.cycle import Cycle


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(pages: list[str]) -> bytes:
    """PDF con una pagina per elemento. Stringa vuota = pagina senza testo."""
    streams: list[bytes] = []
    for text in pages:
        operators = ["BT", "/F1 10 Tf", "40 760 Td", "12 TL"]
        operators += [f"({_escape(line)}) Tj T*" for line in text.split("\n")]
        operators.append("ET")
        streams.append("\n".join(operators).encode("latin-1") if text else b"")
    return _document(streams, "Helvetica")


def build_positioned_pdf(pages: list[list[tuple[int, int, str]]]) -> bytes:
    """PDF con testo a posizioni fisse, in Courier 10 (6 punti per carattere, 12 per riga).
    Ogni pezzo è (riga, colonna, testo) e i pezzi finiscono nel PDF nell'ordine dato: così
    si imita una stampa modificata a mano, dove le righe toccate finiscono in fondo."""
    streams: list[bytes] = []
    for pieces in pages:
        operators = ["BT", "/F1 10 Tf"]
        for row, column, text in pieces:
            operators.append(f"1 0 0 1 {20 + 6 * column} {780 - 12 * row} Tm ({_escape(text)}) Tj")
        operators.append("ET")
        streams.append("\n".join(operators).encode("latin-1"))
    return _document(streams, "Courier")


def _document(streams: list[bytes], font: str) -> bytes:
    """Catalogo, elenco delle pagine, un font e, per ogni pagina, la pagina e il suo testo."""
    kids = " ".join(f"{4 + 2 * index} 0 R" for index in range(len(streams)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(streams)} >>".encode(),
        f"<< /Type /Font /Subtype /Type1 /BaseFont /{font} >>".encode(),
    ]
    for index, stream in enumerate(streams):
        page = (
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * index} 0 R >>"
        )
        objects.append(page.encode())
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
    return _assemble(objects)


def _assemble(objects: list[bytes]) -> bytes:
    output = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_offset = len(output)
    output += f"xref\n0 {len(objects) + 1}\n".encode()
    output += b"0" * 10 + b" 65535 f \n"  # prima voce della tabella xref
    for offset in offsets:
        output += f"{offset:010d} 00000 n \n".encode()
    trailer = f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
    output += (trailer + f"startxref\n{xref_offset}\n%%EOF\n").encode()
    return bytes(output)


def cycle_pdf_text(cycle: "Cycle") -> str:
    """Testo che un PDF di ciclo conterrebbe: ogni valore estratto vi compare."""
    lines = [f"CICLO {cycle.cycle_code} MOTORE {cycle.engine_model}"]
    lines += [f"FONTE {s.manual} TASK {s.task}" for s in cycle.sources]
    for operation in cycle.operations:
        lines.append(f"OPERAZIONE {operation.operation_number} {operation.operation_description}")
        lines.append(f"Targa {operation.machine_tag or '-'} Task {' '.join(operation.task_codes)}")
        if operation.process_sheet:
            lines.append(f"Scheda {operation.process_sheet.code}")
    return "\n".join(lines)


def synthetic_cycle_pdf(cycle: "Cycle") -> bytes:
    return build_pdf([cycle_pdf_text(cycle)])
