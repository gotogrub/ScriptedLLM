from scriptedllm.knowledge.base import KnowledgeBase


def test_search():
    kb = KnowledgeBase(data={
        "products": [
            {"name": "Laptop XYZ", "price": 89990},
            {"name": "Monitor ABC", "price": 42990},
        ],
    })
    results = kb.search("laptop")
    assert len(results) == 1
    assert results[0]["name"] == "Laptop XYZ"


def test_search_empty():
    kb = KnowledgeBase(data={"products": [{"name": "Laptop"}]})
    results = kb.search("phone")
    assert len(results) == 0


def test_get_section():
    kb = KnowledgeBase(data={"delivery": {"standard": "3-7 days"}})
    section = kb.get_section("delivery")
    assert section["standard"] == "3-7 days"


def test_get_all_facts_text():
    kb = KnowledgeBase(data={
        "products": [{"name": "Laptop", "price": 100}],
        "delivery": {"standard": "3 days"},
    })
    text = kb.get_all_facts_text()
    assert "Laptop" in text
    assert "3 days" in text


def test_get_facts_filtered():
    kb = KnowledgeBase(data={
        "products": [{"name": "Laptop"}],
        "delivery": {"standard": "3 days"},
    })
    text = kb.get_all_facts_text(sections=["delivery"])
    assert "Laptop" not in text
    assert "3 days" in text
