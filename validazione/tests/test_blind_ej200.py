"""MG92: le copie cieche EJ200 (errori messi dal programma, stampe solo in italiano)."""

import random
from decimal import Decimal

from cycle_validation.domain.cycle import Operation
from cycle_validation.evaluation.blind_ej200 import (
    CopiesResult,
    _fresh_value,
    mutate,
    render_copies,
)


def op(text: str) -> Operation:
    return Operation(operation_number="0010", operation_description=text)


def test_the_new_value_is_not_in_the_documents() -> None:
    assert _fresh_value("45,00", {Decimal(45), Decimal(90), Decimal(135)}) == "180,00"
    assert _fresh_value("3", set()) == "6"


def test_each_kind_changes_one_thing() -> None:
    rng = random.Random(1)
    numbers = {Decimal(12)}
    text = "Serrare a 12 Nm al massimo, non riutilizzare il dado."
    changed = mutate(op(text), "numero_manuale", numbers, rng)
    assert changed is not None
    assert changed.operation_description == "Serrare a 24 Nm al massimo, non riutilizzare il dado."
    negated = mutate(op(text), "negazione", numbers, rng)
    assert negated is not None
    assert negated.operation_description == "Serrare a 12 Nm al massimo, riutilizzare il dado."
    swapped = mutate(op(text), "limite_invertito", numbers, rng)
    assert swapped is not None
    assert swapped.operation_description == "Serrare a 12 Nm almeno, non riutilizzare il dado."


def test_a_number_not_in_the_documents_is_not_changed() -> None:
    assert mutate(op("Serrare a 12 Nm."), "numero_manuale", {Decimal(7)}, random.Random(1)) is None
    assert mutate(op("Serrare a 12 Nm."), "negazione", set(), random.Random(1)) is None


def test_without_copies_the_reason_is_said() -> None:
    lines = render_copies(CopiesResult(seed=1, asked=10, eligible=0))
    assert (
        lines[0]
        == "Copie cieche (seme 1): 0 su 10 chieste, da 0 operazioni con la descrizione CORRETTO"
    )
    assert "Nessuna copia" in lines[-1]
