from dataclasses import dataclass
from typing import List, Optional, Union


@dataclass
class Source:
    """Represents a search result source."""
    content: str
    score: Union[float, str]
    metadata: Optional[dict] = None


@dataclass
class SearchResult:
    """Represents a search result from Azure Search."""
    content: str
    score: float
    metadata: Optional[dict] = None
    
    @classmethod
    def from_azure_result(cls, azure_result: dict) -> 'SearchResult':
        """Create SearchResult from Azure Search result."""
        content = (
            azure_result.get('content') or 
            azure_result.get('merged_content') or 
            azure_result.get('text') or 
            ''
        )
        
        score = azure_result.get('@search.score', 0.0)
        
        # Extract other metadata
        metadata = {k: v for k, v in azure_result.items() 
                   if not k.startswith('@') and k not in ['content', 'merged_content', 'text']}
        
        return cls(
            content=content,
            score=score,
            metadata=metadata if metadata else None
        )


@dataclass
class RAGResponse:
    """Represents a complete RAG API response."""
    question: str
    answer: str
    sources: List[Source]
    num_sources: int
    success: bool
    error: Optional[str] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            'question': self.question,
            'answer': self.answer,
            'sources': [
                {
                    'content': source.content,
                    'score': source.score,
                    'metadata': source.metadata
                } 
                for source in self.sources
            ],
            'num_sources': self.num_sources,
            'success': self.success,
            'error': self.error
        }