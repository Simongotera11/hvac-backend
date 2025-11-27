"""
Request validation utilities for API endpoints.
Simple manual validation without external dependencies.
"""

from flask import request


def validate_ask_request(request_obj):
    """
    Validate the request data for the /ask endpoint.
    
    Args:
        request_obj: Flask request object
        
    Returns:
        dict: Validated request data
        
    Raises:
        ValueError: If validation fails
    """
    if not request_obj.is_json:
        raise ValueError("Request must be JSON")
    
    data = request_obj.get_json()
    if not data:
        raise ValueError("No JSON data provided")
    
    # Validate question
    question = data.get('question')
    if not question:
        raise ValueError("Question is required")
    
    session_id = data.get('session_id')
    
    
    if not isinstance(question, str):
        raise ValueError("Question must be a string")
    
    if not question.strip():
        raise ValueError("Question cannot be empty")
    
    # Validate top_k (optional)
    top_k = data.get('top_k', 3)  # Default to 3 if not provided
    
    if not isinstance(top_k, int):
        raise ValueError("top_k must be an integer")
    
    if top_k < 1 or top_k > 10:
        raise ValueError("top_k must be between 1 and 10")
    
    return {
        'question': question.strip(),
        'top_k': top_k,
        'session_id': session_id
    }