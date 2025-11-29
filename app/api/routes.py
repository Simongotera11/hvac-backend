from flask import Blueprint, request, jsonify, g, current_app
from app.services.search_service import SearchService
from app.services.openai_service import OpenAIService
from app.api.validators import validate_ask_request
from app.services.auth_service import jwt_required
from app.models import db, ChatSession, ChatMessage
from datetime import datetime

api_bp = Blueprint('api', __name__)

# Don't initialize services at module level - initialize them when needed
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


#  ASK ENDPOINT (REQUIRES AUTH)

@api_bp.route('/ask', methods=['POST'])
@jwt_required
def ask_question():
    try:
        user = g.current_user

        # Validate request
        data = validate_ask_request(request)
        question = data['question']
        top_k = data.get('top_k', 6)
        session_id = data.get("session_id")  # Optional: continue conversation

      
        # CREATE OR LOAD CHAT SESSION
       
        if session_id:
            session = ChatSession.query.get(session_id)
            if not session or session.user_id != user.id:
                return jsonify({"error": "Invalid session"}), 404
        else:
            session = ChatSession(user_id=user.id, title=question[:50])
            db.session.add(session)
            db.session.commit()

        
        # SAVE USER MESSAGE
        
        user_msg = ChatMessage(
            session_id=session.id,
            role="user",
            content=question,
            created_at=datetime.utcnow()
        )
        db.session.add(user_msg)
        db.session.commit()

   
        # Perform Vector Search (lazy init)
      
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

       
        # Query Azure OpenAI + collect tokens (lazy init)
        
        openai_service = get_openai_service()
        answer, usage, cost = openai_service.generate_answer(question, context)

       
        # SAVE ASSISTANT MESSAGE
       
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


#  GET CHAT SESSIONS BY USER (REQUIRES AUTH)

@api_bp.route('/sessions', methods=['GET'])
@jwt_required
def get_user_sessions():
    print("\n\n\nFetching chat sessions endpoint called")
    """Get all chat sessions for the authenticated user"""
    try:
        user = g.current_user
        print(f"\n\n\nFetching sessions for user {user.id}")
        
        # Query sessions ordered by most recent first
        sessions = ChatSession.query.filter_by(user_id=user.id)\
            .order_by(ChatSession.updated_at.desc())\
            .all()
        
        sessions_data = []
        for session in sessions:
            sessions_data.append({
                "id": str(session.id),
                "title": session.title,
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat(),
                "message_count": len(session.messages)
            })
        
        return jsonify({
            "sessions": sessions_data,
            "total": len(sessions_data),
            "success": True
        }), 200
        
    except Exception as e:
        print(f"\n\n\nError fetching sessions: {e}")
        return jsonify({"error": str(e), "success": False}), 500



#  GET CHAT MESSAGES BY SESSION (REQUIRES AUTH)
@api_bp.route('/sessions/<uuid:session_id>/messages', methods=['GET'])
@jwt_required
def get_session_messages(session_id):
    """Get all messages for a specific chat session"""
    try:
        user = g.current_user
        
        # Get the session and verify ownership
        session = ChatSession.query.get(session_id)
        print(f"\n\n\nFetching messages for session {session_id} of user {user.id}")
        
        if not session:
            return jsonify({"error": "Session not found", "success": False}), 404
        
        if session.user_id != user.id:
            return jsonify({"error": "Unauthorized access to this session", "success": False}), 403
        
        
        
        # Get all messages ordered by creation time
        messages = ChatMessage.query.filter_by(session_id=session_id)\
            .order_by(ChatMessage.created_at.asc())\
            .all()
        
        messages_data = []
        for message in messages:
            msg_data = {
                "id": str(message.id),
                "role": message.role,
                "content": message.content,
                "created_at": message.created_at.isoformat()
            }
            
            # Include token/cost data for assistant messages
            if message.role == "assistant":
                msg_data["token_prompt"] = message.token_prompt
                msg_data["token_completion"] = message.token_completion
                msg_data["token_total"] = message.token_total
                msg_data["cost_usd"] = float(message.cost_usd) if message.cost_usd else None
            
            messages_data.append(msg_data)
        
        return jsonify({
            "session_id": str(session.id),
            "session_title": session.title,
            "messages": messages_data,
            "total": len(messages_data),
            "success": True
        }), 200
        
    except Exception as e:
        print(f"\n\n\n\n\n\nError fetching messages: {e}\n\n\n\n\n")
        return jsonify({"error": str(e), "success": False}), 500
    

#  DELETE CHAT SESSION (REQUIRES AUTH)
@api_bp.route('/sessions/<uuid:session_id>', methods=['DELETE'])
@jwt_required
def delete_session(session_id):
    """Delete a specific chat session and all its messages"""
    try:
        user = g.current_user
        
        # Get the session and verify ownership
        session = ChatSession.query.get(session_id)
        
        if not session:
            return jsonify({
                "error": "Session not found",
                "success": False
            }), 404
        
        if session.user_id != user.id:
            return jsonify({
                "error": "Unauthorized access to this session",
                "success": False
            }), 403
        
        # Get message count before deletion (for confirmation)
        message_count = len(session.messages)
        session_title = session.title
        
        # Delete the session (messages will be deleted automatically due to cascade)
        db.session.delete(session)
        db.session.commit()
        
        return jsonify({
            "message": "Session deleted successfully",
            "session_id": str(session_id),
            "session_title": session_title,
            "messages_deleted": message_count,
            "success": True
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "error": str(e),
            "success": False
        }), 500