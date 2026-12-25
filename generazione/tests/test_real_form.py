"""La RDR con le pagine del modulo vero (`rdr_factory.py`): dalla decisione al ciclo in Excel."""

import re
from pathlib import Path

import openpyxl
import pytest
from pdf_factory import build_pdf
from rdr_factory import BLEND_DM, ETCH_DM, FPI_DM, RI, RN, SD, rdr_form
from typer.testing import CliRunner

from cycle_generation.cli import OTHER_NUMBER, app
from cycle_generation.documents import read_supplied, same_document
from cycle_generation.draft import EVENTUAL, TO_TRANSLATE, Draft, DraftOperation, Extras, make_draft
from cycle_generation.errors import GenerationError
from cycle_generation.italian import Phrases, load_phrases
from cycle_generation.rdr import read_rdr
from cycle_generation.review import review
from cycle_generation.rules import load_rules
from cycle_generation.steps import read_decision, sentences
from cycle_generation.tables import read_tables

HEAD = "Part is acceptable after following repair steps."
FIXED = {rule.title for rule in load_rules().fixed}


def draft_of(*steps: str, extras: Extras | None = None, marked: str = "NO") -> Draft:
    data = rdr_form((HEAD, *steps), marked=marked) if steps else rdr_form()
    return make_draft(read_rdr(data), load_rules(), extras)


def worked(draft: Draft) -> list[DraftOperation]:
    return [o for o in draft.operations if o.title not in FIXED]


def test_the_fields_of_the_form() -> None:
    rdr = read_rdr(rdr_form())
    assert (rdr.shown, rdr.marked, rdr.marked_page) == ("EJ11111R-01", True, 6)
    (part,) = rdr.parts  # gli altri tre riquadri sono «N/A»
    assert (part.number, part.description) == ("AB12345P07", "RING-TEST CATCHER")
    assert part.serials == ("ZZZ00001", "ZZZ00002")
    assert rdr.fields["Submission No."] == SD
    assert rdr.fields["Modulo"] == "M99 Test Turbine Rotor"
    assert rdr.fields["P/N del modulo"] == "M99100G002"  # vicino al S/N, ma non insieme
    assert rdr.fields["S/N del modulo"] == "M99001"
    assert rdr.fields["Tipo di danno"] == ""  # «N/A»
    assert rdr.fields["Categoria del difetto"] == "3 Minor"
    assert rdr.fields["Condizione del pezzo"].startswith("Repair in accordance with existing RI")
    assert rdr.pictures == (2, 3, 4, 5)
    assert rdr.other_rdrs() == ("EJ22222", "EJ33333")


def test_the_cycle_comes_from_the_steps_of_the_decision() -> None:
    draft = draft_of()
    assert [o.number for o in draft.operations] == [
        *["005", "010", "020", "050", "070", "072", "075", "080", "090", "100"]
    ]
    by_number = {o.number: o for o in draft.operations}
    assert by_number["005"].description == (
        "RIPARAZIONE RING-TEST CATCHER. LAVORO DA FARE COME INDICATO NELLA RDR EJ11111R-01 "
        f"(RIF. SD {SD})."
    )
    assert by_number["050"].description == (
        "RIMUOVERE METALLO IN RILIEVO E/O SPIGOLI VIVI, SE PRESENTI, DALLE ZONE INTERESSATE "
        f"SECONDO SP {BLEND_DM}. PER LE ZONE VEDERE IL DT."
    )
    assert "NON SONO AMMESSE CRICCHE." in by_number["070"].description
    balancing = by_number["072"]
    assert balancing.eventual and balancing.description.startswith(EVENTUAL)
    assert balancing.codes == (RN, RI)
    assert by_number["080"].description.endswith("ESEGUITE IN OP. 050, 070, 072 E 075.")
    checklist = by_number["100"].description.split("\n")[1:]
    assert checklist[0] == "[  ] 010 PRELIEVO" and "[  ] 072 BILANCIATURA (EVENTUALE)" in checklist
    assert [o.number for o in draft.operations if o.dt] == ["050", "070", "090"]


def test_the_words_of_the_defect_are_not_a_repair() -> None:
    """«During execution of blending … dents have been found» dice come è nato il difetto."""
    draft = draft_of(f"1) Local FPI of affected areas to {FPI_DM}.")
    assert [o.title for o in worked(draft)] == ["FPI"]


def test_an_unknown_step_is_never_lost() -> None:
    draft = draft_of(
        "1) Blend the dents.", "2) Apply the special paint, 2 coats.", f"3) Local FPI to {FPI_DM}."
    )
    blend, paint, fpi = worked(draft)
    assert (blend.number, paint.number, fpi.number) == ("050", "060", "070")
    assert paint.title == "PASSO 2 DELLA RDR"
    assert "«Apply the special paint, 2 coats.»" in paint.description
    assert paint.missing[:2] == ("che operazione è", TO_TRANSLATE)


def test_a_sentence_known_in_part_stays_in_english() -> None:
    (blend,) = worked(draft_of("1) Blend the dents to a max. depth of 0.5 mm. No cracks allowed."))
    assert "TESTO DELLA RDR: «Blend the dents to a max. depth of 0.5 mm.»" in blend.description
    assert "NON SONO AMMESSE CRICCHE." in blend.description
    assert TO_TRANSLATE in blend.missing


def test_the_text_of_the_rdr_is_never_filled_in() -> None:
    (blend,) = worked(draft_of("1) Blend {worked} and {checklist}."))
    assert "«Blend {worked} and {checklist}.»" in blend.description


def test_steps_in_another_order_are_renumbered() -> None:
    draft = draft_of("1) Local FPI.", "2) Blend the dents.", "3) Local FPI.", marked="YES")
    assert [(o.number, o.title) for o in draft.operations][:7] == [
        ("005", "DESCRIZIONE DEL LAVORO"),
        ("010", "PRELIEVO"),
        ("020", "PRESA IN CARICO"),
        ("030", "FPI"),
        ("040", "RACCORDATURA"),
        ("050", "FPI"),
        ("060", "MARCATURA"),
    ]
    assert any("rinumerate" in note for note in draft.notes)


def test_a_step_with_more_works_gives_more_operations() -> None:
    draft = draft_of("1) Clean the area. Local FPI. No cracks allowed.", "2) Blend and etch it.")
    assert [o.title for o in worked(draft)] == ["LAVAGGIO", "FPI", "RACCORDATURA", "ATTACCO ACIDO"]
    cleaning, fpi, blend, _ = worked(draft)
    assert "CRICCHE" in fpi.description and "CRICCHE" not in cleaning.description
    assert "la frase ha più lavori" in blend.missing[0]


@pytest.mark.parametrize(
    ("sentence", "denied"),
    [
        ("No etching.", True),
        ("Etching is not required.", True),
        ("Etch the area. No cracks allowed.", False),
        ("Etch without exceeding 2 minutes.", False),
    ],
)
def test_a_work_the_rdr_denies_is_pointed_out(sentence: str, denied: bool) -> None:
    (etch,) = worked(draft_of(f"1) {sentence}"))
    assert any("di NON farla" in item for item in etch.missing) is denied


def test_a_remark_without_a_work_becomes_a_note() -> None:
    draft = draft_of("1) Blend the dents.", "NOTE: keep the part dry.")
    assert len(worked(draft)) == 1
    assert "NOTE della decisione, da leggere: «keep the part dry.»" in draft.notes


def test_a_decision_without_numbers_or_works() -> None:
    draft = make_draft(read_rdr(rdr_form(("Blend the dents.",), marked="NO")), load_rules())
    assert [o.title for o in worked(draft)] == ["RACCORDATURA"]
    assert any("non ha passi numerati" in note for note in draft.notes)
    refused = make_draft(read_rdr(rdr_form(("The part is scrap.",), marked="NO")), load_rules())
    assert not worked(refused)
    assert "La decisione comincia con: «The part is scrap.»" in refused.notes
    assert "La decisione non chiede lavorazioni riconosciute: leggila." in refused.notes
    inspected = next(o for o in refused.operations if o.number == "080")
    assert inspected.description == "COLLAUDO VISIVO DELLE LAVORAZIONI."


def test_the_steps_keep_the_wrapped_lines_and_the_split_codes() -> None:
    rows = ["1) Blend to E2-A-11-22-33-", "01A-650A-D, max.", "2. passes.", "2) FPI."]
    first, second = read_decision([(3, rows[:2] + rows[3:])]).steps
    assert first.text == "Blend to E2-A-11-22-33-01A-650A-D, max." and second.text == "FPI."
    assert sentences("Clean i.a.w. S.P. X-1. Use max. 2 g. Dry.") == [
        "Clean i.a.w. S.P. X-1.",
        "Use max. 2 g.",
        "Dry.",
    ]


def test_every_phrase_keeps_numbers_and_codes() -> None:
    phrases = load_phrases()
    said = phrases.translate(f"Carry out local etching on the repaired areas, refer to {ETCH_DM}")
    assert said == f"ESEGUIRE ATTACCO ACIDO LOCALE SULLE ZONE RIPARATE, RIFERIRSI A {ETCH_DM}"
    # una frase scritta male in frasi.yaml non cambia un limite
    assert Phrases({"max 5 mm": "MASSIMO 6 MM"}).translate("max 5 mm") is None
    assert Phrases({"see {code}": "VEDERE"}).translate(f"see {FPI_DM}") is None


def test_the_correlation_table_gives_the_sheet(tmp_path: Path) -> None:
    book = openpyxl.Workbook()
    sheet = book.active
    assert sheet is not None
    sheet.append(["Tabella di prova"])
    sheet.append(["FPI to SP", "Scheda", "Impianto"])
    sheet.append([FPI_DM, "SP99 (ES99)", "Impianto uno"])
    sheet.append([f"{ETCH_DM} / altro", "SP88", None])
    sheet.append([f"{ETCH_DM}", "SP77", "Vasca due"])
    path = tmp_path / "tabella.xlsx"
    book.save(path)
    extras = Extras(read_tables((path,)))
    etch, fpi = worked(
        draft_of(f"1) Local etching to {ETCH_DM}.", f"2) Local FPI to {FPI_DM}.", extras=extras)
    )
    assert fpi.sheet == "Scheda: SP99 (ES99); Impianto: Impianto uno"
    assert "conferma di scheda e impianto" in fpi.missing
    assert etch.sheet.split("\n") == ["1) Scheda: SP88", "2) Scheda: SP77; Impianto: Vasca due"]
    (other,) = worked(draft_of("1) Local FPI to E2-A-99-22-33-06A-351A-D.", extras=extras))
    assert not other.sheet and any("specialista" in item for item in other.missing)
    (tmp_path / "rotta.xlsx").write_bytes(b"niente")
    with pytest.raises(GenerationError, match=r"\.xlsx"):
        read_tables((tmp_path / "rotta.xlsx",))


def data_module() -> bytes:
    foot = f"{FPI_DM}\nEffectivity: XX200, 101\nUNCLASSIFIED Page 1"
    return build_pdf(
        [
            f"UNCLASSIFIED\nStandard Practices - FPI\nDMC: {FPI_DM}\nIssue no: 006\n{foot}",
            f"Support equipment\nLampada di prova\nConsumables, materials and expendables\nNone\n{foot}",
            f"Procedure\n1 Clean the part. Refer to {ETCH_DM}.\n2 Apply the penetrant.\n"
            f"Requirements after job completion\nPut away the tools.\n{foot}",
        ]
    )


def test_a_data_module_given_with_the_rdr(tmp_path: Path) -> None:
    """Il testo del data module è inventato: con uno vero è da provare."""
    supplied, problems = read_supplied([("dm.pdf", data_module()), ("no.pdf", b"x")])
    assert problems == ["Documento non usato, no.pdf: non è un PDF."]
    (module,) = supplied
    assert module.sections["tools"] == ("Lampada di prova",) and not module.sections["consumables"]
    assert module.sections["procedure"][1:] == ("2 Apply the penetrant.",)
    draft = draft_of(f"1) Local FPI to {FPI_DM}.", extras=Extras(documents=supplied))
    (fpi,) = worked(draft)
    assert fpi.tools == "Lampada di prova"
    assert not any(item.startswith("leggere") for item in fpi.missing)
    assert any(f"richiama anche {ETCH_DM}" in item for item in fpi.missing)
    assert {d.code: d.given for d in draft.documents if d.kind == "data module"} == {
        FPI_DM: True,
        ETCH_DM: False,
        BLEND_DM: False,
    }


@pytest.mark.parametrize(
    ("one", "other", "same"),
    [
        (RN, RN.removesuffix("-05"), True),
        (FPI_DM, FPI_DM.removesuffix("-D"), False),
        ("RN-XX-200-0001", "RN-XX-200-00012", False),
        (RI, f"{RI}-07", True),
    ],
)
def test_the_same_document_with_and_without_the_issue(one: str, other: str, same: bool) -> None:
    assert same_document(one, other) is same


def test_the_validation_agrees_with_the_draft() -> None:
    rdr = read_rdr(rdr_form())
    checked = review(make_draft(rdr, load_rules()), rdr)
    assert checked.operations["075"].startswith("Testo: No errors found.")
    said = "\n".join([*checked.operations.values(), checked.source])
    assert not re.search(r"diverso|non esiste|wrong|errato", said, re.IGNORECASE)


def test_the_command_with_everything(tmp_path: Path) -> None:
    (tmp_path / "RDR EJ99999R.pdf").write_bytes(rdr_form())
    (tmp_path / "dm.pdf").write_bytes(data_module())
    out = tmp_path / "ciclo.xlsx"
    args = ["bozza", str(tmp_path / "RDR EJ99999R.pdf"), "--uscita", str(out)]
    result = CliRunner().invoke(app, [*args, "--documento", str(tmp_path / "dm.pdf")])
    assert result.exit_code == 0, result.output
    book = openpyxl.load_workbook(out)
    assert book.sheetnames == [
        *["Testata", "Ciclo", "Da dove viene", "Documenti", "Dai documenti"],
        *["Foto per il DT", "Passi", "Da guardare"],
    ]
    assert book.active is not None and book.active.title == "Ciclo"
    head = {row[0]: row[1] for row in book["Testata"].iter_rows(values_only=True)}
    assert head["DISEGNO (P/N)"] == "AB12345P07" and head["CICLO (ID di MOS)"] is None
    assert len(book["Foto per il DT"]._images) == 4
    assert book["Da guardare"]["A2"].value == OTHER_NUMBER


def test_the_example_to_try_by_hand(tmp_path: Path) -> None:
    """`esempi/`: la prova di `COPILOT.md` 2.6, con tutti i fogli dell'Excel."""
    examples = Path(__file__).parents[1] / "esempi"
    out = tmp_path / "ciclo.xlsx"
    args = ["bozza", str(examples / "rdr.pdf"), "--uscita", str(out)]
    args += ["--documento", str(examples / "documenti" / "data-module.pdf")]
    args += ["--tabella", str(examples / "tabelle" / "tabella.xlsx")]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 0, result.output
    assert "Operazioni: 005, 010, 020, 050, 070" in result.output
    book = openpyxl.load_workbook(out)
    assert len(book.sheetnames) == 8
    assert any("SP99" in str(value) for row in book["Ciclo"].values for value in row)
