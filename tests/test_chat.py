from unittest.mock import MagicMock


def test_followup_uses_only_selected_chat(client, auth_headers, monkeypatch):
    search = MagicMock()
    search.search_documents.return_value = [{"content": "Manual excerpt", "metadata_storage_path": "aHR0cHM6Ly9ibG9iL0hWQUMucGRm"}]
    model = MagicMock()
    model.generate_answer.return_value = ("See the E3 alarm.", {}, 0)
    monkeypatch.setattr("app.api.routes.get_search_service", lambda: search)
    monkeypatch.setattr("app.api.routes.get_openai_service", lambda: model)

    def ask(question, **fields):
        response = client.post("/api/v1/ask", headers=auth_headers,
                               json={"question": question, **fields})
        assert response.status_code == 200, response.get_json()
        return response.get_json()["session_id"]

    selected = ask("What does E3 mean on unit X?")
    ask("Unrelated boiler question")
    assert model.generate_answer.call_args.args[2] == []
    assert ask("How do I clear it?", session_id=selected) == selected
    assert model.generate_answer.call_args.args == (
        "How do I clear it?", "[1]\nManual excerpt", [
            {"role": "user", "content": "What does E3 mean on unit X?"},
            {"role": "assistant", "content": "See the E3 alarm."},
        ],
    )
    query = search.search_documents.call_args.args[0]
    assert "How do I clear it?" in query and "unit X" in query
    assert "boiler" not in query
    history = client.get(f"/api/v1/sessions/{selected}/messages", headers=auth_headers).get_json()
    source = history["messages"][-1]["sources"][0]
    assert (source["id"], source["manual"], source["content"]) == (1, "HVAC.pdf", "Manual excerpt")


def test_signed_pdf_is_issued_only_for_owned_saved_passage(app, client, auth_headers, monkeypatch):
    from app.models import User, db
    from app.services.auth_service import create_token

    blob = "editions/Unit A.pdf"
    search = MagicMock()
    search.search_documents.return_value = [{
        "content": "The actuator is controlled by ECB1.",
        "page": 73, "metadata_storage_name": "Unit A.pdf",
        "metadata_storage_path": "https://chatbothvac.blob.core.windows.net/hvac/editions/Unit%20A.pdf",
    }]
    model = MagicMock()
    model.generate_answer.return_value = ("ECB1 [1].", {}, 0)
    monkeypatch.setattr("app.api.routes.get_search_service", lambda: search)
    monkeypatch.setattr("app.api.routes.get_openai_service", lambda: model)
    signer = MagicMock(return_value="https://example.invalid/manual.pdf?sig=test#page=73")
    monkeypatch.setattr("app.api.routes.sign_pdf", signer)
    result = client.post("/api/v1/ask", json={"question": "Which board?"}, headers=auth_headers).get_json()
    source = result["sources"][0]
    assert source["page"] == 73 and source["blob"] == blob
    _, _, message_id, number = source["pdf_path"].split("/")
    endpoint = f"/api/v1/messages/{message_id}/sources/{number}/link"
    assert client.get(endpoint).status_code == 401
    with app.app_context():
        other = User(email="another@example.invalid", password_hash="unused")
        db.session.add(other)
        db.session.commit()
        token = create_token(other.id, app.config["SECRET_KEY"])
    assert client.get(endpoint, headers={"Authorization": f"Bearer {token}"}).status_code == 404
    signer.assert_not_called()
    response = client.get(endpoint, headers=auth_headers)
    assert response.get_json()["url"].endswith("#page=73")
    assert response.cache_control.no_store
    signer.assert_called_once_with(blob, 73)
