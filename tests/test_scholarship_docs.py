"""End-to-end checks for the two scholarship Word lists."""
from datetime import date, timedelta

from docx import Document

from agent import scholarship_docs as docs


def test_applied_stays_in_catalogue_not_application_reminders(tmp_path, monkeypatch):
    monkeypatch.setattr(docs, "OUT", tmp_path)
    monkeypatch.setattr(docs, "CONTACT_NOTE", "Test note")

    def record(name, status, days):
        return dict(id=name, name=name, status=status, country="Test", region="europe",
                    uni="University", levels=["phd"], field="Computing", support="Test",
                    url="https://example.org/" + name,
                    deadline=(date.today() + timedelta(days=days)).isoformat())

    entries = [record("AlreadySent", "applied", 2), record("NextCall", "preparing", 10),
               record("Hidden", "skipped", 7), record("LaterCall", "new", 40)]
    state = {"scholarships": {s["id"]: s for s in entries}}
    todo = Document(docs.todo_doc(state))
    assert [row.cells[1].text for row in todo.tables[0].rows[1:]] == ["NextCall", "LaterCall"]

    catalogue = Document(docs.opportunities_doc(state))
    paragraphs = "\n".join(p.text for p in catalogue.paragraphs)
    assert "NextCall" in paragraphs
    assert not any(name in paragraphs for name in ("AlreadySent", "Hidden", "LaterCall"))
    rows = {r.cells[0].text: r for t in catalogue.tables[1:] for r in t.rows[1:]}
    assert set(rows) == {"AlreadySent", "NextCall", "LaterCall"}
    assert "ارسال شد" in rows["AlreadySent"].cells[-1].text
