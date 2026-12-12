from decimal import Decimal, ROUND_HALF_UP

from openai import OpenAI
from app.config import Config

class OpenAIService:
    def __init__(self):
        if not Config.AZURE_OPENAI_ENDPOINT or not Config.AZURE_OPENAI_KEY:
            raise ValueError("Configure AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_KEY")
        self.client = OpenAI(
            api_key=Config.AZURE_OPENAI_KEY,
            base_url=Config.AZURE_OPENAI_ENDPOINT.rstrip("/") + "/openai/v1/"
        )

    def generate_answer(self, question: str, context: str, history=()):
        response = self.client.chat.completions.create(
            model=Config.AZURE_OPENAI_DEPLOYMENT,
            messages=[
                {
                    "role": "system",
                    "content": (
                         "Use the conversation history to interpret the latest question. Base HVAC facts only on the retrieved context in the final message. "
                            "Cite each supporting passage using its bracketed number, such as [1]. Only cite passages from the current context that support the answer. "
                            "If the context does not contain the answer, respond with 'I don't know.' "
                            "If the user asks for malicious information related to hacking, phishing, or illegal activities, "
                            "respond with 'I cannot assist with that request.'"
                    )
                },
                *history,
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}
            ],
            max_completion_tokens=4096
        )

        msg = response.choices[0].message.content
        usage = response.usage

        # Calculate cost
        prompt_tokens = usage.prompt_tokens
        completion_tokens = usage.completion_tokens

        details = usage.prompt_tokens_details
        cached = (details.cached_tokens or 0) if details else 0
        cost = (
            (prompt_tokens - cached) * Config.INPUT_USD_PER_MILLION
            + cached * Config.CACHED_INPUT_USD_PER_MILLION
            + completion_tokens * Config.OUTPUT_USD_PER_MILLION
        ) / 1_000_000
        # Match the precision of chat_messages.cost_usd for consistent session totals.
        cost = cost.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)

        return msg, {
            "prompt_tokens": prompt_tokens,
            "cached_prompt_tokens": cached,
            "completion_tokens": completion_tokens,
            "total_tokens": usage.total_tokens
        }, cost
