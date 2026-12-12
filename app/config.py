import os
from decimal import Decimal
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Azure Search
    AZURE_SEARCH_ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT")
    AZURE_SEARCH_INDEX = os.getenv("AZURE_SEARCH_INDEX_NAME")
    AZURE_SEARCH_KEY = os.getenv("AZURE_SEARCH_API_KEY")
    
    # Azure OpenAI
    AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
    AZURE_OPENAI_KEY = os.getenv("AZURE_OPENAI_KEY")
    AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_GPT54_MINI_DEPLOYMENT", "gpt-5.4-mini")
    INPUT_USD_PER_MILLION = Decimal(os.getenv("AZURE_INPUT_USD_PER_MILLION", "0.75"))
    CACHED_INPUT_USD_PER_MILLION = Decimal(os.getenv("AZURE_CACHED_INPUT_USD_PER_MILLION", "0.075"))
    OUTPUT_USD_PER_MILLION = Decimal(os.getenv("AZURE_OUTPUT_USD_PER_MILLION", "4.50"))
    
    # API Settings
    DEFAULT_TOP_K = int(os.getenv("DEFAULT_TOP_K", 3))
    MAX_CONTEXT_LENGTH = int(os.getenv("MAX_CONTEXT_LENGTH", 15000))
    # Frontend URL for CORS
    FRONTEND_URL = os.getenv("FRONTEND_URL")
