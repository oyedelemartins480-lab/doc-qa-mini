import io
import json
from pathlib import Path

import pytest

from docqa import Index
from docqa.chunks import read, split
from docqa.cli import main
from docqa.index import terms
from docqa.llm import LlmError, ask, bad_citations, prompt

HANDBOOK = Path(__file__).parent.parent / "examples/library-handbook.md"


@pytest.fixture(scope="module")
def index():
    return Index(read([HANDBOOK]))


@pytest.mark.parametrize("question, expected", [
    ("How much is the fine for late books?", "₦50 per day"),
    ("When does the library close on Saturday?", "4pm on Saturdays"),
    ("How many books can a postgraduate borrow?", "eight books"),
    ("What does colour printing cost?", "₦100 a page"),
    ("Can I take past question papers home?", "cannot leave the building"),
    ("What happens if I lose a book?", "₦1,000 processing fee"),
    ("How many people fit in a group study room?", "eight people"),
    ("How many times can I renew a book?", "renewed twice"),
])
def test_finds_the_right_sentence_first(index, question, expected):
    assert expected in index.search(question)[0].sentence


def test_questions_it_cannot_answer(capsys):
    for q in ("Who is the vice chancellor?", "Is there parking for motorcycles?", "zzz"):
        assert main([str(HANDBOOK), "-q", q]) == 1
        assert "Not in the documents" in capsys.readouterr().out


def test_line_numbers_point_at_the_text(index):
    lines = HANDBOOK.read_text(encoding="utf-8").splitlines()
    for p in index.passages:
        assert p.text.split("\n")[0].startswith(lines[p.line - 1].strip())


def test_passages_never_cross_a_heading():
    parts = split("# A\none\n\ntwo\n# B\nthree", "f")
    assert [(p.heading, p.text, p.line) for p in parts] == [("A", "one\ntwo", 2), ("B", "three", 6)]
    assert len(split("word " * 60 + "\n\n" + "word " * 60, "f")) == 2


def test_terms():
    assert terms("The library's opening hours") == terms("library open hour")
    assert terms("what is the") == []


def test_rare_words_weigh_more(index):
    assert index.idf("midnight") > index.idf("book")


def test_prompt_numbers_the_passages(index):
    hits = index.search("late books")
    messages = prompt("late books", hits)
    assert "[1]" in messages[1]["content"] and "ignore them" in messages[0]["content"]
    assert bad_citations("Yes [1], and [7] says so [2].", 3) == [7]


def test_llm_call(index, monkeypatch):
    seen = {}

    def fake(request, timeout):
        seen["url"], seen["auth"], seen["body"] = request.full_url, request.headers.get("Authorization"), json.loads(request.data)
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": " ₦50 a day [1] "}}]}).encode())

    hits = index.search("late fine")
    with pytest.raises(LlmError, match="LLM_BASE_URL"):
        monkeypatch.delenv("LLM_BASE_URL", raising=False)
        ask("q", hits)
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:11434/v1/")
    monkeypatch.setenv("LLM_MODEL", "m")
    monkeypatch.setenv("LLM_API_KEY", "k")
    assert ask("q", hits, fake) == "₦50 a day [1]"
    assert (seen["url"], seen["auth"], seen["body"]["temperature"]) == ("http://localhost:11434/v1/chat/completions", "Bearer k", 0)
    with pytest.raises(LlmError):
        ask("q", hits, lambda *a, **k: io.BytesIO(b"{}"))


def test_folder_and_missing_file(tmp_path, capsys):
    (tmp_path / "a.txt").write_text("The gate closes at ten.")
    (tmp_path / "b.pdf").write_bytes(b"%PDF")
    assert main([str(tmp_path), "-q", "When does the gate close?"]) == 0
    assert "a.txt:1" in capsys.readouterr().out
    assert main([str(tmp_path / "none.md"), "-q", "x"]) == 2
