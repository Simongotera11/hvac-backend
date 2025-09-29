class RAGAPIError(Exception):
    """Base exception for RAG API errors."""
    pass


class SearchServiceError(RAGAPIError):
    """Exception raised when Azure Search service encounters an error."""
    pass


class OpenAIServiceError(RAGAPIError):
    """Exception raised when OpenAI service encounters an error."""
    pass


class ConfigurationError(RAGAPIError):
    """Exception raised when there are configuration issues."""
    pass


class ValidationError(RAGAPIError):
    """Exception raised when request validation fails."""
    pass
