"""La conoscenza EJ200 dei casi sintetici resta uguale a quella costruita dalle fixture."""

from pathlib import Path

from ej200_fixtures import make_store

from cycle_validation.kb.stores import LocalDirObjectStore

CASES = Path(__file__).parent / "fixtures" / "casi"


def test_exported_ej200_knowledge_matches_the_test_fixtures() -> None:
    expected = make_store()
    exported = LocalDirObjectStore(CASES / "ej200" / "conoscenza")
    assert exported.list_keys("") == expected.list_keys("")
    for key in expected.list_keys(""):
        assert exported.get_bytes(key) == expected.get_bytes(key), key
