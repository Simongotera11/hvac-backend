# app/services/__init__.py
"""
Services module for RAG API.

This module contains business logic services for:
- Azure Search operations
- OpenAI API interactions
- Document processing
"""

from .search_service import SearchService
from .openai_service import OpenAIService

__all__ = [
    'SearchService',
    'OpenAIService'
]

def get_search_service():
    """Get a SearchService instance."""
    return SearchService()

def get_openai_service():
    """Get an OpenAIService instance."""
    return OpenAIService()

