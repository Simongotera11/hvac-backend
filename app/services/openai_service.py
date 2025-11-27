from openai import AzureOpenAI
from app.config import Config

GPT4O_MINI_PROMPT_COST = 0.000015  
GPT4O_MINI_COMPLETION_COST = 0.00006  

class OpenAIService:
    def __init__(self):
        self.client = AzureOpenAI(
            api_key=Config.AZURE_OPENAI_KEY,
            api_version="2024-05-01-preview",
            azure_endpoint=Config.AZURE_OPENAI_ENDPOINT
        )

    def generate_answer(self, question: str, context: str):
        response = self.client.chat.completions.create(
            model=Config.AZURE_OPENAI_DEPLOYMENT,
            messages=[
                {
                    "role": "system",
                    "content": (
                         "You are a helpful assistant that answers based only on the provided context. "
                            "If the context does not contain the answer, respond with 'I don't know.' "
                            "If the user asks for malicious information related to hacking, phishing, or illegal activities, "
                            "respond with 'I cannot assist with that request.'"
                    )
                },
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}
            ],
            temperature=0.2,
            max_tokens=4096
        )

        msg = response.choices[0].message.content
        usage = response.usage

        # Calculate cost
        prompt_tokens = usage.prompt_tokens
        completion_tokens = usage.completion_tokens

        cost = (
            prompt_tokens * GPT4O_MINI_PROMPT_COST +
            completion_tokens * GPT4O_MINI_COMPLETION_COST
        )

        return msg, {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": usage.total_tokens
        }, cost
