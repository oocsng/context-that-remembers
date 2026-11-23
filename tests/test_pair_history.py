"""Lịch sử đổi xưng hô theo trang."""
from src import pair_history as ph


def entry(page="P-01", before="chị - em", after="tớ - cậu", b="Chào em", a="Chào cậu"):
    return {"chapter": "C", "page_id": page, "speaker": "Lene", "listener": "Siora", "scope": "present",
            "before": {"pair": before, "lines": {"b1": b, "b2": "Ừ"}},
            "after": {"pair": after, "lines": {"b1": a, "b2": "Ừ"}}}


def test_missing_or_broken_file_is_an_empty_history(tmp_path):
    assert ph.load(tmp_path / "none.json") == []
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert ph.load(bad) == []


def test_add_keeps_entries_and_stamps_the_time(tmp_path):
    f = tmp_path / "h.json"
    saved = ph.add(entry(), f)
    ph.add(entry(page="P-02"), f)
    assert saved["at"] and len(ph.load(f)) == 2
    assert not list(tmp_path.glob("*.tmp"))  # no half-written file left behind


def test_for_page_is_newest_first_and_filters_chapter_and_page(tmp_path):
    f = tmp_path / "h.json"
    ph.add(entry(after="tao - mày"), f)
    ph.add(entry(page="P-02"), f)
    ph.add(entry(after="anh - em"), f)
    got = ph.for_page("C", "P-01", f)
    assert [e["after"]["pair"] for e in got] == ["anh - em", "tao - mày"]
    assert ph.for_page("OTHER", "P-01", f) == []


def test_changed_lines_lists_only_lines_that_differ():
    assert ph.changed_lines(entry()) == [("b1", "Chào em", "Chào cậu")]
    assert ph.changed_lines(entry(a="Chào em")) == []


def test_history_is_capped(tmp_path, monkeypatch):
    monkeypatch.setattr(ph, "MAX_ENTRIES", 3)
    f = tmp_path / "h.json"
    for i in range(5):
        ph.add(entry(page=f"P-{i}"), f)
    assert [e["page_id"] for e in ph.load(f)] == ["P-2", "P-3", "P-4"]


def test_env_variable_sets_the_default_file(tmp_path, monkeypatch):
    monkeypatch.setenv("MVP_PAIR_HISTORY", str(tmp_path / "env.json"))
    ph.add(entry())
    assert (tmp_path / "env.json").exists()
