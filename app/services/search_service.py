from azure.search.documents import SearchClient
from azure.search.documents.models import QueryType
from azure.core.credentials import AzureKeyCredential
from app.config import Config

class SearchService:
    def __init__(self):
        self.client = SearchClient(
            endpoint=Config.AZURE_SEARCH_ENDPOINT,
            index_name=Config.AZURE_SEARCH_INDEX,
            credential=AzureKeyCredential(Config.AZURE_SEARCH_KEY)
        )
    
    def search_documents(self, query: str, top_k: int = None) -> list:
        try:
            top_k = top_k or Config.DEFAULT_TOP_K
            results = self.client.search(
                search_text=query,
                query_type=QueryType.SIMPLE,
                top=top_k
            )
            return list(results)
        except Exception as e:
            raise Exception(f"Error during search: {str(e)}")