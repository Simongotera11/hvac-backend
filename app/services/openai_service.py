from openai import AzureOpenAI
from app.config import Config
# from app.utils.exceptions import OpenAIServiceError
# from app.utils.exceptions import OpenAIServiceError

class OpenAIService:
    def __init__(self):
        self.client = AzureOpenAI(
            api_key=Config.AZURE_OPENAI_KEY,
            api_version="2024-05-01-preview",
            azure_endpoint=Config.AZURE_OPENAI_ENDPOINT
        )
    
    def generate_answer(self, question: str, context: str) -> str:
        print(context)
        try:
            response = self.client.chat.completions.create(
                model=Config.AZURE_OPENAI_DEPLOYMENT,
                
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that answers based only" 
                     "on the provided context. If the context does not contain the answer, respond with 'I don't know.' If user ask for malicius informatio related to hacking, phishing, or other illegal activities," 
                     "respond with 'I cannot assist with that request.'"},
                    {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}
                ],
                temperature=0.2,
                max_tokens=16383
            )
            return response.choices[0].message.content
        except Exception as e:
            raise Exception(f"Error during openai call: {str(e)}")#OpenAIServiceError(f"Error calling Azure OpenAI: {str(e)}")