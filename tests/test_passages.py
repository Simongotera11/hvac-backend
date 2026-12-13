from app.services.passages import select_passages


def test_late_passage_from_second_document_wins_within_budget():
    query = "Which board controls the damper actuator?"
    evidence = "The rooftop control board controls the damper actuator."
    results = [{"content": "Board dimensions and tolerances. " * 1200},
               {"merged_content": "Installation notes. " * 1500 + evidence}]
    sources = select_passages(results, query, query, 1200)
    assert evidence in sources[0]["content"]
    assert sources[0]["rank"] == 2 and sources[0]["offset"] > 15000
    assert len("\n\n".join(p["content"] for p in sources)) <= 1200


def test_deduplicates_shared_passages_and_skips_empty_results():
    sources = select_passages([{}, {"text": "Fault E17"}, {"chunk": "Fault E17"}],
                               "E17", "E17", 1000)
    assert [p["content"] for p in sources] == ["Fault E17"]


def test_overlap_preserves_both_ends_and_counts_shared_text_once():
    for document in ("filter filter ".ljust(1500) + "filter monthly",
                     "filter monthly".ljust(1500) + "filter filter"):
        sources = select_passages([{"content": document}], "filter", "filter", len(document))
        assert [(p["offset"], p["content"]) for p in sources] == [(0, document)]


def test_bridge_merges_two_selected_windows_and_renumbers_citations():
    document = "filter filter ".ljust(900) + " ".ljust(400) + "filter".ljust(900) + "filter filter"
    other = "filter service"
    sources = select_passages([{"content": document}, {"content": other}],
                              "filter", "filter", len(document) + len(other) + 2)
    assert [p["content"] for p in sources] == [document, other]
    assert [p["id"] for p in sources] == [1, 2]
