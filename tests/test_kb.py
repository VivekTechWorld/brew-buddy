from brewbuddy.kb import KB_DIR, load_entries

VALID_TOPICS = {"storage", "brewing", "health-safety", "orders", "caffeine", "products", "offers"}


def test_kb_has_expected_number_of_entries():
    assert 15 <= len(load_entries()) <= 20


def test_ids_are_unique_and_match_filenames():
    entries = load_entries()
    assert len({e.id for e in entries}) == len(entries)
    filenames = sorted(p.stem for p in KB_DIR.glob("*.yaml"))
    assert filenames == sorted(e.id for e in entries)


def test_every_entry_has_known_topic_and_text():
    for e in load_entries():
        assert e.topic in VALID_TOPICS, e.id
        assert len(e.text) > 20, e.id


def test_kb_folder_contains_only_entry_files():
    # baseline.py reads every file in kb/, so stray files would leak into the prompt.
    assert all(p.suffix == ".yaml" for p in KB_DIR.iterdir())
