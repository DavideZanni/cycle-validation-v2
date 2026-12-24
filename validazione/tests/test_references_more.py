"""Rimandi a un'altra operazione (MG146, MG151, 7-12; numeri inventati)."""

from cycle_validation.checks.references import wrong_references
from cycle_validation.domain.cycle import Cycle, Operation


def _cycle(description: str) -> tuple[Cycle, Operation]:
    operations = [
        Operation(operation_number="010", operation_description=description),
        Operation(operation_number="100", operation_description="LAVORO"),
    ]
    return Cycle(operations=operations), operations[0]


def test_operation_of_a_number_is_a_reference() -> None:
    cycle, operation = _cycle("RACCORDARE COME NELLA 100 / BLEND AS IN THE OPERATION OF 110")
    assert wrong_references(cycle, operation) == [
        "rimanda a «OPERATION OF 110», ma il ciclo non ha l'operazione 110"
    ]


def test_an_operation_of_another_cycle_is_not_checked() -> None:
    for text in (
        "IDENTIFICARE I DIFETTI TRAMITE I DETTAGLI TECNICI OP. 45-50 DEL CICLO ABC-0000-1",
        "IDENTIFY THE DEFECTS AS PER OP. 45 OF THE ROUTER ABC-0000-1",
    ):
        cycle, operation = _cycle(text)
        assert wrong_references(cycle, operation) == [], text
    # senza «del ciclo» resta un rimando di questo ciclo
    cycle, operation = _cycle("VEDI OP. 45")
    assert len(wrong_references(cycle, operation)) == 1
