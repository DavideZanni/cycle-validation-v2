"""La memoria con un massimo (`recent.py`)."""

from concurrent.futures import ThreadPoolExecutor

from cycle_validation.recent import Recent


def test_the_oldest_is_forgotten() -> None:
    memory: Recent[int, str | None] = Recent(2)
    for key in (1, 2, 1, 3):  # riscrivere una voce non ne toglie altre
        memory.put(key, None if key == 3 else str(key))
    assert [key in memory for key in (1, 2, 3)] == [False, True, True]
    assert memory.get(2, "altro") == "2" and memory.get(1, "altro") == "altro"
    assert memory.get(3, "altro") is None


def test_many_threads_never_pass_the_limit() -> None:
    memory: Recent[int, int] = Recent(50)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda n: memory.put(n, n), range(20_000)))
    assert len(memory) == 50
