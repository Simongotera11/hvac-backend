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
