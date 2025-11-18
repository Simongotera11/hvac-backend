from flask import Blueprint, request, jsonify
from app.services.search_service import SearchService
from app.services.openai_service import OpenAIService
from app.api.validators import validate_ask_request
#from app.utils.exceptions import SearchServiceError, OpenAIServiceError

api_bp = Blueprint('api', __name__)

# Initialize services
search_service = SearchService()
openai_service = OpenAIService()

@api_bp.route('/ask', methods=['POST'])
def ask_question():
    try:
        # Validate request
        data = validate_ask_request(request)
        question = data['question']
        top_k = data.get('top_k', 6)
        
        # Search for relevant documents
        results = search_service.search_documents(question, top_k)
        
        if not results:
            return jsonify({
                "question": question,
                "answer": "I couldn't find any relevant information to answer your question.",
                "sources": [],
                "num_sources": 0,
                "success": True
            })
        
        # Process results and generate answer
        context_parts = []
        sources = []
        
        for result in results:
            print(result,"\n\n")
            
            content = result.get('content') or result.get('merged_content') or result.get('text') or result.get('chunk')
            if content:
                context_parts.append(content)
                sources.append({
                    "content": content[:500] + "..." if len(content) > 500 else content,
                    "score": result.get('@search.score', 'N/A')
                })
        
        context = "\n\n".join(context_parts)
        if len(context) > 15000:
            context = context[:15000]
        
        answer = openai_service.generate_answer(question, context)
        
        return jsonify({
            "question": question,
            "answer": answer,
            "sources": sources,
            "num_sources": len(sources),
            "success": True
        })
    
    except Exception as e:
        Exception(f"Error during search: {str(e)}")
        return jsonify({"error": str(e), "success": False}), 500
    except ValueError as e:
        return jsonify({"error": str(e), "success": False}), 400
    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {str(e)}", "success": False}), 500

@api_bp.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "healthy", "message": "RAG API is running"})