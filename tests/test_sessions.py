from app.models import ChatMessage, db


def test_session_cost_is_sum_of_recorded_replies(app, client, auth_headers, test_session):
    session_id = test_session.id
    with app.app_context():
        for amount in ("0.000018", "0.000026", 0, None):
            db.session.add(ChatMessage(session_id=session_id, role="assistant",
                                       content="Saved answer", cost_usd=amount))
        db.session.commit()
    history = client.get(f"/api/v1/sessions/{session_id}/messages", headers=auth_headers).get_json()
    overview = client.get("/api/v1/sessions", headers=auth_headers).get_json()
    assert history["total_cost_usd"] == 0.000044
    assert overview["sessions"][0]["total_cost_usd"] == history["total_cost_usd"]
    assert [msg["cost_usd"] for msg in history["messages"]] == [0.000018, 0.000026, 0.0, None]
