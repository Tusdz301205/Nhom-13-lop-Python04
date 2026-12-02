"""Khởi tạo danh mục công bố cho kho nghiệp vụ mới."""
import json
from pathlib import Path

from storage import JsonStore


CATALOG = Path(__file__).resolve().parent / "catalog" / "tours.json"


def load_published_references():
    with CATALOG.with_name("references.json").open(encoding="utf-8") as stream:
        return json.load(stream)


def open_tour_store(data_dir):
    store = JsonStore(Path(data_dir) / "tours.json")
    if not store.path.exists():
        if not CATALOG.is_file():
            raise FileNotFoundError(f"Thiếu danh mục tour: {CATALOG}")
        tours = JsonStore(CATALOG).read()["tours"]

        def initialize(state):
            if not store.path.exists():
                state["tours"].update(tours)

        store.update(initialize)
    return store
