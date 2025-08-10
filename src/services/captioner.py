import os
from typing import Optional

from openai import AzureOpenAI


def generate_witty_caption(location: str, description: str) -> str:
    """Generate a short, witty caption for the pothole/cartoon image.

    Uses Azure OpenAI per project requirement. Configure with env:
    - AZURE_OPENAI_ENDPOINT
    - AZURE_OPENAI_API_KEY
    - AZURE_OPENAI_DEPLOYMENT (chat model deployment name)
    """
    endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
    api_key = os.environ.get("AZURE_OPENAI_API_KEY")
    deployment = os.environ.get("AZURE_OPENAI_DEPLOYMENT")
    if not endpoint or not api_key or not deployment:
        # Fall back to a deterministic short caption if not configured
        return f"Pothole at {location}: {description[:60]}..."

    client = AzureOpenAI(azure_endpoint=endpoint, api_key=api_key, api_version="2024-10-21")

    messages = [
        {"role": "system", "content": "You are a concise, witty copywriter. Reply with one line only."},
        {"role": "user", "content": f"Create a clever one-liner caption for a cartoonized photo of a road pothole. Location: {location}. Details: {description}. Keep it under 120 characters."},
    ]

    resp = client.chat.completions.create(model=deployment, messages=messages, temperature=0.6, max_tokens=60)
    text = (resp.choices[0].message.content or "").strip()
    return text or f"Pothole at {location}."


