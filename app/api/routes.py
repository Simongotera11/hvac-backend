from flask import Blueprint, request, jsonify, g, current_app
from app.services.search_service import SearchService
from app.services.openai_service import OpenAIService
from app.api.validators import validate_ask_request
from app.services.auth_service import jwt_required
from app.models import db, ChatSession, ChatMessage
from datetime import datetime

api_bp = Blueprint('api', __name__)


def get_search_service():
    """Lazy initialization of search service"""
    if not hasattr(g, 'search_service'):
        g.search_service = SearchService()
    return g.search_service

def get_openai_service():
    """Lazy initialization of OpenAI service"""
    if not hasattr(g, 'openai_service'):
        g.openai_service = OpenAIService()
    return g.openai_service


@api_bp.route('/ask', methods=['POST'])
@jwt_required
def ask_question():
    try:
        user = g.current_user

        # Validate request
        data = validate_ask_request(request)
        question = data['question']
        top_k = data.get('top_k', 6)
        session_id = data.get('session_id')  # Optional: continue conversation
        print(f"\n\n\nSession ID: {session_id},{data}\n")

        if session_id:
            session = ChatSession.query.get(session_id)
            print("\n\n\n\nLoaded session:", session)
            if not session or session.user_id != user.id:
                return jsonify({"error": "Invalid session"}), 404
        else:
            session = ChatSession(user_id=user.id, title=question[:50])
            db.session.add(session)
            db.session.commit()

       
        user_msg = ChatMessage(
            session_id=session.id,
            role="user",
            content=question,
            created_at=datetime.utcnow()
        )
        db.session.add(user_msg)
        db.session.commit()

     
        search_service = get_search_service()
        results = search_service.search_documents(question, top_k)

        if not results:
            answer = "I couldn't find any relevant information."
            assistant_msg = ChatMessage(
                session_id=session.id,
                role="assistant",
                content=answer,
                created_at=datetime.utcnow()
            )
            db.session.add(assistant_msg)
            db.session.commit()

            return jsonify({
                "session_id": str(session.id),
                "question": question,
                "answer": answer,
                "sources": [],
                "num_sources": 0,
                "success": True
            })

        # Build context
        context_parts, sources = [], []
        for result in results:
            content = (
                result.get("content")
                or result.get("merged_content")
                or result.get("text")
                or result.get("chunk")
            )
            if content:
                context_parts.append(content)
                sources.append({
                    "content": content[:500] + "..." if len(content) > 500 else content,
                    "score": result.get("@search.score", None)
                })

        context = "\n\n".join(context_parts)
        if len(context) > 15000:
            context = context[:15000]

      
        openai_service = get_openai_service()
        answer, usage, cost = openai_service.generate_answer(question, context)

 
        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=answer,
            token_prompt=usage.get("prompt_tokens"),
            token_completion=usage.get("completion_tokens"),
            token_total=usage.get("total_tokens"),
            cost_usd=cost,
            created_at=datetime.utcnow(),
        )

        db.session.add(assistant_msg)
        db.session.commit()

        return jsonify({
            "session_id": str(session.id),
            "question": question,
            "answer": answer,
            "sources": sources,
            "num_sources": len(sources),
            "tokens": usage,
            "cost_usd": float(cost),
            "success": True
        })

    except Exception as e:
        return jsonify({"error": str(e), "success": False}), 500