"""MG217 (scelta dell'utente, 22-12): un valore che non è nel testo si cerca nel disegno del PDF
originale. Codici, testi e disegni inventati."""

import io
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from pdf_factory import build_pdf, build_positioned_pdf
from PIL import Image

from cycle_validation.checks.base import CheckContext, make_result
from cycle_validation.checks.figures import Drawings, _read_values, pages_to_look, wanted_values
from cycle_validation.checks.missing_details import with_missing_details
from cycle_validation.config import AgentSettings, load_profile
from cycle_validation.domain.check import (
    MANUAL_CHECK,
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Target,
    Usage,
    Verdict,
)
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.errors import SourceUnavailableError
from cycle_validation.ingest.document import page_views
from cycle_validation.ingest.figures import (
    FIGURE_PROMPT,
    BedrockFigureReader,
    FigureReader,
    Images,
    parse_figures,
)
from cycle_validation.ingest.originals import OriginalPdfs
from cycle_validation.kb.ej200 import Ej200Catalog, Ej200KnowledgeBase
from cycle_validation.kb.port import DocumentInfo
from cycle_validation.kb.stores import InMemoryObjectStore
from cycle_validation.report.legacy_payload import feedback_text
from cycle_validation.services.machines import StaticMachineRegistry

PAGE_1 = "Repair report introduction with general information about damaged turbine disc"
PAGE_2 = (
    "Ream the three holes according to Figure 2\n"
    "Inspect surface roughness according to Figure 1\n"
    "Figure 1 Holes position\nFigure 2 Edges detail"
)
TEXT = f"<!-- page 1 -->\n{PAGE_1}\n<!-- page 2 -->\n{PAGE_2}\n"
CATALOG = "cat.json"
SAMPLE = "campione/"
DRAWN = """FIGURA 1
rugosità: 1,6 Ra
diametro: max 8,17 mm (3 holes)
FIGURA 2
spigoli: 0,1-0,6 mm (break edges)
raggio: min 6 mm"""

EDGES = "ALESARE, VALORE MASSIMO DEL DIA 8.17MM, ROMPERE GLI SPIGOLI 0.1-0.6. TRE POSIZIONI VEDI DT"
EDGES_NOTE = "Spigoli 0.1-0.6 mm: il testo rimanda alla figura 2, non dà valori"
ROUGH = "VERIFICARE LA RUGOSITÀ DEI TRE FORI LAVORATI VALORE RICHIESTO 1.6 RA"
ROUGH_NOTE = "Valore rugosità 1.6 Ra non nel testo, può essere nella figura 1"


@pytest.fixture(autouse=True)
def _small_views(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Il modello è finto: le immagini si preparano piccole, tranne nel test sulle loro misure."""
    if "enlarged_tiles" not in request.node.name:
        monkeypatch.setattr("cycle_validation.ingest.document._VIEW_PX", 100)


class Model:
    """Il modello finto: risponde sempre con lo stesso disegno e conta le chiamate."""

    def __init__(self, answer: str = DRAWN) -> None:
        self.answer, self.calls = answer, 0

    def __call__(self, images: Images) -> tuple[str, Usage]:
        assert len(images) == 7
        self.calls += 1
        return self.answer, Usage(input_tokens=10, sessions=1)


def make_store(name: str = "X1 - Holes.pdf", pages: list[str] | None = None) -> InMemoryObjectStore:
    entry = {
        "code": "XY00012R-01",
        "kind": "RDR",
        "issue": "01",
        "document_id": "X1_-_Holes-0a1b2c3d",
        "content_hash": "h1",
        "references": ["XY00012R"],
    }
    return InMemoryObjectStore(
        {
            CATALOG: [entry],
            "text/X1_-_Holes-0a1b2c3d/h1.md": TEXT,
            f"{SAMPLE}RDR/{name}": build_pdf(pages or [PAGE_1, PAGE_2]),
        }
    )


def knowledge(tmp_path: Path, store: InMemoryObjectStore) -> Ej200KnowledgeBase:
    return Ej200KnowledgeBase(
        "v",
        Ej200Catalog(store, CATALOG),
        tmp_path / "kb",
        store,
        text_prefix="text/",
        originals=OriginalPdfs(store, [SAMPLE]),
        tags=list,
    )


def check(
    kb: Ej200KnowledgeBase,
    reader: FigureReader,
    repo_root: Path,
    *cases: tuple[str, str],
    seconds: float = 60,
) -> tuple[list[CheckResult], Drawings]:
    (document,) = kb.find_manuals("XY00012R")
    operations = [
        Operation(operation_number=f"{n}0", operation_description=text, machine_tag="AB1")
        for n, (text, _) in enumerate(cases, start=2)
    ]
    ctx = CheckContext(
        Cycle(operations=operations),
        kb,
        StaticMachineRegistry([]),
        load_profile("ej200", repo_root / "config" / "profiles"),
    )
    evidence = Evidence(document_key=document.key, version="01", page=2, line=4, quote="Ream")
    results = [
        make_result(
            CheckName.OPERATION_DESCRIPTION,
            Target.operation(index, operation),
            Reason.VERIFICATO,
            f"Il documento descrive la lavorazione. {MANUAL_CHECK}{note}.",
            evidence=[evidence],
            decided_by="agent",
        )
        for index, (operation, (_, note)) in enumerate(zip(operations, cases, strict=True))
    ]
    drawings = Drawings(reader, seconds)
    return with_missing_details(ctx, results, lambda _: [document], drawings), drawings


def one(tmp_path: Path, repo_root: Path, text: str, note: str, drawn: str = DRAWN) -> CheckResult:
    kb = knowledge(tmp_path, make_store())
    return check(kb, FigureReader(kb.page_views, Model(drawn)), repo_root, (text, note))[0][0]


# --- dal ciclo alla cella


def test_the_values_in_the_drawings_are_ok_and_the_page_is_read_once(
    tmp_path: Path, repo_root: Path
) -> None:
    kb, model = knowledge(tmp_path, make_store()), Model()
    reader = FigureReader(kb.page_views, model)
    (edges, rough), drawings = check(
        kb, reader, repo_root, (EDGES, EDGES_NOTE), (ROUGH, ROUGH_NOTE)
    )
    assert feedback_text(edges) == (
        "No errors found. Trovato in XY00012R-01, pag. 2. Letto nel disegno: figura 2, pag. 2: "
        "spigoli 0,1-0,6 mm (break edges)."
    )
    assert feedback_text(rough).endswith("Letto nel disegno: figura 1, pag. 2: rugosità 1,6 Ra.")
    assert model.calls == 1 and drawings.states == {"letta": 2}
    assert drawings.measures["rugosità"] == 2 and drawings.measures["altro"] == 0
    assert edges.usage.sessions + rough.usage.sessions == 1
    check(kb, reader, repo_root, (EDGES, EDGES_NOTE))  # un altro ciclo, stessa pagina
    assert model.calls == 1


@pytest.mark.parametrize(
    ("note", "drawn", "read"),
    [
        # la nota vera di C3 020: «raggio spigoli» è una grandezza sola
        ("Raggio spigoli 0.1-0.6 mm non scritto", DRAWN, "spigoli 0,1-0,6 mm (break edges)"),
        (
            "Raggio spigoli 0.1-0.6 mm non scritto",
            "FIGURA 2\nraggio: 0,1-0,6 mm",
            "raggio 0,1-0,6 mm",
        ),
        (EDGES_NOTE, "FIGURA 1\nspigoli: 0,1-0,6 mm", "spigoli 0,1-0,6 mm"),  # stessa pagina
        (EDGES_NOTE, "FIGURA 2\nspigoli: 0,1/0,6 mm", "spigoli 0,1/0,6 mm"),  # la barra di C3
        (EDGES_NOTE, "FIGURA 2\nspigoli: 0.1 / 0.6", "spigoli 0.1 / 0.6"),
    ],
)
def test_the_edges_are_found_as_a_radius_and_in_the_other_figure_of_the_page(
    note: str, drawn: str, read: str, tmp_path: Path, repo_root: Path
) -> None:
    text = feedback_text(one(tmp_path, repo_root, EDGES, note, drawn))
    assert text.startswith("No errors found.") and f"pag. 2: {read}." in text


@pytest.mark.parametrize(
    "text",
    ["ALTEZZA MIN 0.75 MAX 6.5MM", "altezza min 0,75 mm, max 6,5 mm", "altezza 0,75 min, 6,5 max"],
)
def test_two_limits_of_the_same_dimension(text: str) -> None:
    """MG222: il «max» del secondo numero non è il limite del primo."""
    assert [(item.limit, item.values) for item in _read_values(text)] == [
        ("min", frozenset({(Decimal("0.75"), "mm")})),
        ("max", frozenset({(Decimal("6.5"), "mm")})),
    ]


def test_the_page_of_c3(tmp_path: Path, repo_root: Path) -> None:
    """Il disegno vero di C3 (22-12): i due valori nella figura 2, nella 1 solo una tolleranza di
    posizione. La nota della 035 citava la figura 1."""
    drawn = (
        "FIGURA 1\ntolleranza: posizione ø0,2 B C\nFIGURA 2\n"
        "spigoli: 0,1/0,6 mm (chamfer or blend)\nrugosità: 1,6 Ra (surf. roughness)"
    )
    kb = knowledge(tmp_path, make_store())
    cases = (
        (EDGES, "Raggio spigoli 0.1-0.6 mm non scritto"),
        (ROUGH, "Valore rugosità 1.6 Ra non riportato, può essere nella figura 1"),
        ("DIAMETRO 8,17 MM", "diametro 8,17 mm, figura 1"),
    )
    (edges, rough, bore), drawings = check(
        kb, FigureReader(kb.page_views, Model(drawn)), repo_root, *cases
    )
    assert "figura 2, pag. 2: spigoli 0,1/0,6 mm" in feedback_text(edges)
    assert "figura 2, pag. 2: rugosità 1,6 Ra" in feedback_text(rough)
    assert edges.verdict is rough.verdict is Verdict.CORRETTO
    # la tolleranza non è il diametro del foro: non è «altro» da leggere
    assert bore.verdict is Verdict.WARNING and "0,2" not in feedback_text(bore)
    assert drawings.measures == {"altro": 3, "spigoli": 3, "rugosità": 3}


def test_a_drawing_without_a_number_is_named_by_its_page(tmp_path: Path, repo_root: Path) -> None:
    result = one(tmp_path, repo_root, EDGES, EDGES_NOTE, "FIGURA ?\nspigoli: 0,1-0,6 mm")
    assert "Letto nel disegno: disegno di pag. 2: spigoli 0,1-0,6 mm." in feedback_text(result)


def test_a_different_value_stays_a_warning_and_is_shown(tmp_path: Path, repo_root: Path) -> None:
    result = one(tmp_path, repo_root, EDGES, EDGES_NOTE, "FIGURA 2\nspigoli: 0,2-0,5 mm")
    assert result.verdict is Verdict.WARNING
    text = feedback_text(result)
    assert "Nel disegno si legge altro: figura 2, pag. 2: spigoli 0,2-0,5 mm." in text


@pytest.mark.parametrize(
    "drawn",
    [
        "NESSUN DISEGNO",
        "FIGURA 2\nspigoli: 0,[?]-0,6 mm",
        "FIGURA 2\nprofondità: 0,1-0,6 mm",  # un'altra grandezza
        "FIGURA 2\nraggio: 0,6 mm",
        "FIGURA 1\nspigoli: 0,2-0,5 mm",  # un altro valore, in un'altra figura
    ],
)
def test_what_the_drawing_does_not_say_stays_a_warning(
    drawn: str, tmp_path: Path, repo_root: Path
) -> None:
    result = one(tmp_path, repo_root, EDGES, EDGES_NOTE, drawn)
    assert result.verdict is Verdict.WARNING
    assert "Guardato: figura 2, pag. 2; il valore non si legge: guardalo sul PDF." in feedback_text(
        result
    )


def test_the_opposite_limit_another_unit_and_a_material_are_not_confirmed(
    tmp_path: Path, repo_root: Path
) -> None:
    limit = one(tmp_path, repo_root, "RAGGIO MASSIMO 6 MM", "raggio massimo 6 mm, figura 2")
    assert limit.verdict is Verdict.WARNING and "raggio min 6 mm" in feedback_text(limit)
    unit = one(
        tmp_path, repo_root, "SPIGOLI 0,1-0,6 MM", "spigoli 0,1-0,6 mm, figura 2",
        "FIGURA 2\nspigoli: 0,1-0,6 in",
    )  # fmt: skip
    assert unit.verdict is Verdict.WARNING
    two = one(
        tmp_path, repo_root, "SPIGOLI 0,1-0,6 MM, GRANA 120",
        "spigoli 0,1-0,6 mm, figura 2; grana 120",
    )  # fmt: skip
    assert two.verdict is Verdict.WARNING
    assert "Grana 120. Letto nel disegno: figura 2" in feedback_text(two)


# --- quando non si può leggere resta l'avviso di prima


def test_without_the_pdf_or_s3_or_the_model_the_warning_is_the_old_one(
    tmp_path: Path, repo_root: Path
) -> None:
    before = "Il valore può essere nella figura 2, pag. 2: guardala sul PDF."

    class Denied(InMemoryObjectStore):
        def list_keys(self, prefix: str) -> list[str]:
            raise SourceUnavailableError("S3 non raggiungibile (ClientError).")

    def broken(images: Images) -> tuple[str, Usage]:
        raise TimeoutError

    ok = make_store()
    cases: list[tuple[InMemoryObjectStore, Any, float, str]] = [
        (make_store("Altro documento.pdf"), Model(), 60, "pdf non trovato"),
        (Denied(ok._objects), Model(), 60, "s3 non risponde"),
        (ok, broken, 60, "modello non risponde"),
        (ok, Model(), 0, "tempo"),
    ]
    for number, (store, model, seconds, state) in enumerate(cases):
        kb = knowledge(tmp_path / str(number), store)
        reader = FigureReader(kb.page_views, model)
        (result,), drawings = check(kb, reader, repo_root, (EDGES, EDGES_NOTE), seconds=seconds)
        assert result.verdict is Verdict.WARNING and before in feedback_text(result), state
        assert drawings.states == {state: 1}


# --- il PDF giusto


def test_the_pdf_is_recognised_by_its_text(tmp_path: Path) -> None:
    def found(store: InMemoryObjectStore, folder: str) -> bool:
        kb = knowledge(tmp_path / folder, store)
        (document,) = kb.find_manuals("XY00012R")
        return kb.page_views(document, 2) is not None

    assert found(make_store(), "stesso nome")
    assert found(make_store("RDR XY00012R-01 scan.pdf"), "codice e issue nel nome")
    assert found(make_store("X1 - Holes_rev2.pdf", ["", ""]), "revisione")
    assert found(make_store(pages=["Cover", PAGE_1, PAGE_2]), "una pagina più avanti")
    # stesso nome, altro testo; un'altra issue; una scansione con un nome solo simile
    other = "Completely unrelated content about gearbox lubrication intervals and torque wrench"
    assert not found(make_store(pages=[other, other]), "altro testo")
    assert not found(make_store("XY00012R-02.pdf"), "altra issue")
    assert not found(make_store("RDR XY00012R-01 scan.pdf", ["", ""]), "scansione simile")
    assert found(make_store(pages=["", ""]), "scansione con lo stesso nome")


def test_the_rows_of_the_original_page_put_label_and_value_together() -> None:
    """MG220: in un modulo Excel i valori stanno nel PDF lontano dalle etichette."""
    words = [(4, 0, "General repair decision category recordable approval nominee signature")]
    pieces = [
        (0, 30, "Parts to be marked with RDR No.:"),
        (2, 0, "Future arising:"),
        *words,
        (2, 17, "NO"),
        (0, 0, "Category deviation:"),
        (0, 64, "YES"),
    ]
    store = InMemoryObjectStore({f"{SAMPLE}A 1.pdf": build_positioned_pdf([pieces])})
    rows = OriginalPdfs(store, [SAMPLE]).rows("A_1-0a1b2c3d", "ZZ", 1, words[0][2])
    assert rows is not None
    assert rows[0].split() == [
        "Category",
        "deviation:",
        "Parts",
        "to",
        "be",
        "marked",
        "with",
        "RDR",
        "No.:",
        "YES",
    ]
    assert rows[1].split() == ["Future", "arising:", "NO"]


def test_the_highest_revision_and_a_long_name() -> None:
    long = "Repair of the front bearing support housing " * 3
    pdf = build_pdf([PAGE_1])
    store = InMemoryObjectStore(
        {f"{SAMPLE}{name}.pdf": pdf for name in ("A 1", "A 1_rev2", "A 1_rev10", long.strip())}
    )
    originals = OriginalPdfs(store, [SAMPLE])
    keys = [key for key, _ in originals._candidates(SAMPLE, "A_1-0a1b2c3d", "ZZ")]
    assert keys == [f"{SAMPLE}A 1_rev10.pdf", f"{SAMPLE}A 1_rev2.pdf", f"{SAMPLE}A 1.pdf"]
    cut = f"{long.replace(' ', '_')[:80]}-0a1b2c3d"
    assert originals.page(cut, "ZZ", 1, PAGE_1) is not None
    assert originals.page(cut, "ZZ", 1, PAGE_2) is None  # il nome tagliato da solo non basta


def test_the_page_is_sent_whole_and_in_six_enlarged_tiles() -> None:
    views = page_views(build_pdf([PAGE_1]), "x", 0)
    sizes = [Image.open(io.BytesIO(data)).size for data, _ in views]
    assert len(sizes) == 7 and len(set(sizes[1:])) == 1
    assert all(max(size) <= 1568 and size[0] * size[1] <= 1_160_000 for size in sizes)
    # il riquadro è largo poco più di mezza pagina: più di due volte più grande dell'intera
    assert sizes[1][0] / 0.56 > 2 * sizes[0][0]


# --- le domande e le risposte del modello


def test_the_model_is_never_told_the_value(tmp_path: Path) -> None:
    sent: dict[str, Any] = {}

    class Client:
        def invoke_model(self, **kwargs: Any) -> dict[str, Any]:
            sent.update(kwargs)
            answer = {
                "content": [{"type": "thinking", "thinking": "…"}, {"type": "text", "text": DRAWN}],
                "usage": {"input_tokens": 1_000_000, "output_tokens": 0},
                "stop_reason": "end_turn",
            }
            return {"body": io.BytesIO(json.dumps(answer).encode())}

    settings = AgentSettings(model="eu.modello", direct_input_price=0.1)
    text, usage = BedrockFigureReader(settings, Client())([(b"x", "image/png")])
    assert text == DRAWN and usage.sessions == 1 and usage.cost_usd == pytest.approx(0.1)
    message = json.loads(sent["body"])["messages"][0]["content"]
    assert sent["modelId"] == "eu.modello"
    assert [part["type"] for part in message] == ["image", "text"]
    assert message[1]["text"] == FIGURE_PROMPT


def test_the_answer_is_read_line_by_line() -> None:
    lines = parse_figures(
        "**FIGURA 2**\n- spigoli: 0,1-0,6 mm\nnota senza numeri: sì\nraggio: [?] mm\n"
        "Figura ?\ndiametro: 8,17 mm\n"
    )
    assert [(line.figure, line.text) for line in lines] == [
        ("2", "spigoli: 0,1-0,6 mm"),
        (None, "diametro: 8,17 mm"),
    ]


@pytest.mark.parametrize(
    ("part", "description", "expected"),
    [
        (EDGES_NOTE, EDGES, [("spigoli", {"0.1", "0.6"}, "")]),
        (ROUGH_NOTE, ROUGH, [("rugosità", {"1.6"}, "")]),
        ("rugosità non nel testo", ROUGH, [("rugosità", {"1.6"}, "")]),
        ("diametro 8,17 mm", EDGES, [("diametro", {"8.17"}, "max")]),
        ("8,17 mm non scritto", EDGES, [("diametro", {"8.17"}, "max")]),
        ("raggio 6 mm", "6 MM DI RAGGIO", [("raggio", {"6"}, "")]),
        (
            "lunghezza e larghezza 5 mm",
            "LUNGHEZZA E LARGHEZZA MIN 5 MM",
            [("larghezza", {"5"}, "min"), ("lunghezza", {"5"}, "min")],
        ),
        ("rugosità Ra 1,6", "RUGOSITÀ RA 1.6", [("rugosità", {"1.6"}, "")]),
        # il punto dice anche altro: il disegno non lo chiude
        ("spigoli 0,1-0,6 mm e grana 120", EDGES, []),
        ("spigoli 0,1-0,6 mm e altezza", EDGES, []),
        ("temperatura 20 °C", "TEMPERATURA 20 °C", []),
        ("vedi figura 2", EDGES, []),
    ],
)
def test_the_values_to_look_for(
    part: str, description: str, expected: list[tuple[str, set[str], str]]
) -> None:
    found = [
        (item.dimension, {n for n, _ in item.values}, item.limit)
        for item in wanted_values(part, description)
    ]
    assert found == [
        (name, {Decimal(n) for n in values}, limit) for name, values, limit in expected
    ]


def test_the_pages_to_look_at(tmp_path: Path) -> None:
    path = tmp_path / "a.md"
    path.write_text(
        "<!-- page 1 -->\nsee Figure 9\n<!-- page 4 -->\nFigure 1 Hole\n<!-- page 7 -->\n"
        "**Figure 2** Edges\n<!-- page 8 -->\nblend per Figure 2\n",
        "utf-8",
    )
    document = DocumentInfo(key="A", path=path)
    evidence = [Evidence(document_key="A", page=8, line=8, quote="blend")]

    def pages(note: str, description: str = "") -> tuple[str | None, list[int]]:
        figure, found = pages_to_look(note, description, [document], evidence)
        return figure, [page for _, page in found]

    assert pages("nella figura 2") == ("2", [7])  # la didascalia, non chi la nomina
    assert pages("raggio non scritto") == (None, [7, 4, 1])  # prima le vicine
    assert pages("figura 5", "VEDI FIGURA 5 DEL DT") == (None, [7, 4, 1])  # quella del DT
    assert pages("figura 6") == ("6", [8])
