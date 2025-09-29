import os
#from dotenv import load_dotenv

#load_dotenv()

class Config:
    # Azure Search
    AZURE_SEARCH_ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT")
    AZURE_SEARCH_INDEX = os.getenv("AZURE_SEARCH_INDEX_NAME")
    AZURE_SEARCH_KEY = os.getenv("AZURE_SEARCH_API_KEY")
    
    # Azure OpenAI
    AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
    AZURE_OPENAI_KEY = os.getenv("AZURE_OPENAI_KEY")
    AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")
    
    # API Settings
    DEFAULT_TOP_K = int(os.getenv("DEFAULT_TOP_K", 3))
    MAX_CONTEXT_LENGTH = int(os.getenv("MAX_CONTEXT_LENGTH", 15000))
    # Frontend URL for CORS
    FRONTEND_URL = os.getenv("FRONTEND_URL")
    
    
    @classmethod
    def validate_config(cls):
        required_vars = [
            cls.AZURE_SEARCH_ENDPOINT,
            cls.AZURE_SEARCH_INDEX,
            cls.AZURE_SEARCH_KEY,
            cls.AZURE_OPENAI_ENDPOINT,
            cls.AZURE_OPENAI_KEY,
            cls.AZURE_OPENAI_DEPLOYMENT
        ]
        
        missing = [var for var in required_vars if not var]
        if missing:

            raise ValueError(f"Missing required environment variables")

