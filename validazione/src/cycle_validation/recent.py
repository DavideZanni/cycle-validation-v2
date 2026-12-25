"""Una memoria con un massimo: il servizio resta acceso per mesi e non deve crescere senza fine."""

import threading


class Recent[K, V]:
    """Gli ultimi `limit` valori scritti; oltre, si dimentica il più vecchio. Si può usare da più
    thread."""

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._items: dict[K, V] = {}
        self._lock = threading.Lock()

    def __len__(self) -> int:
        return len(self._items)

    def __contains__(self, key: K) -> bool:
        return key in self._items

    def get[D](self, key: K, default: D) -> V | D:
        """Il valore di `key`, o `default` se non c'è (più)."""
        return self._items.get(key, default)

    def put(self, key: K, value: V) -> None:
        """Scrive `value` e, se le voci sono troppe, toglie la più vecchia."""
        with self._lock:
            self._items[key] = value
            if len(self._items) > self._limit:
                del self._items[next(iter(self._items))]
