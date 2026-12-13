import time

from openai import OpenAI, RateLimitError

from app.config import settings

_client = OpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)

MAX_ATTEMPTS = 6
WAIT_SECONDS = 10

def call_llm(messages: list[dict]) -> str:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = _client.chat.completions.create(
                model=settings.model,
                messages=messages,
                temperature=0,
                reasoning_effort="low",
            )
            return response.choices[0].message.content or ""
        except RateLimitError:
            if attempt == MAX_ATTEMPTS:
                raise
            print(f"rate limit hit, waiting {WAIT_SECONDS}s (attempt {attempt}/{MAX_ATTEMPTS})")
            time.sleep(WAIT_SECONDS)
    