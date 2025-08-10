import base64
import os
import io
from typing import Optional

import requests
from openai import AzureOpenAI


class AzureImageConfig:
    def __init__(self) -> None:
        # Allow a dedicated endpoint for images, else fall back to normal endpoint
        self.endpoint: Optional[str] = (
            os.environ.get("AZURE_OPENAI_IMAGE_ENDPOINT")
            or os.environ.get("AZURE_OPENAI_ENDPOINT")
        )
        self.api_key: Optional[str] = os.environ.get("AZURE_OPENAI_API_KEY")
        self.deployment: Optional[str] = os.environ.get("AZURE_OPENAI_IMAGE_DEPLOYMENT") or os.environ.get("AZURE_OPENAI_DEPLOYMENT")
        self.api_version: str = os.environ.get("AZURE_OPENAI_IMAGE_API_VERSION", "2025-04-01-preview")


def generate_image_png_bytes(prompt: str, size: str = "1024x1024") -> Optional[bytes]:
    cfg = AzureImageConfig()
    if not cfg.endpoint or not cfg.api_key or not cfg.deployment:
        return None

    client = AzureOpenAI(azure_endpoint=cfg.endpoint, api_key=cfg.api_key, api_version=cfg.api_version)
    resp = client.images.generate(model=cfg.deployment, prompt=prompt, size=size)
    b64 = resp.data[0].b64_json
    return base64.b64decode(b64)


def cartoonize_image_bytes(
    image_bytes: bytes,
    *,
    size: str = "1024x1024",
    reference_bytes: Optional[bytes] = None,
    reference_name: str = "reference.png",
    scene_hint: Optional[str] = None,
) -> Optional[bytes]:
    """Use Azure OpenAI gpt-image-1 to cartoonize an existing photo (image-to-image edit).

    Optionally provide a style/character reference image via reference_bytes to influence humor/style.
    Falls back to None if env not set or request fails; caller can handle fallback (e.g., OpenCV).
    """
    cfg = AzureImageConfig()
    if not cfg.endpoint or not cfg.api_key or not cfg.deployment:
        return None

    # Use raw HTTP for compatibility (SDK may lack edits)
    url = f"{cfg.endpoint}/openai/deployments/{cfg.deployment}/images/edits?api-version={cfg.api_version}"
    base_directive = (
        "Turn this photo into a funny, humorous cartoon while preserving the scene layout. "
        "Use bold outlines, saturated colors, and playful exaggeration. If a reference image is provided, "
        "use it as comedic style inspiration (colors, vibe, character energy). "
        "Make the referenced character visibly smaller than surrounding vehicles/people and integrate it into the scene naturally. "
        "Where appropriate, add a small speech bubble for the character with the text 'sad meow meow'. "
        "Do not add violent or offensive content."
    )
    if scene_hint:
        base_directive += f" Context: {scene_hint}. If there is a pothole, place the character near the pothole as if slipping/fallen beside it."
    prompt = base_directive

    # Build multipart form with repeated 'image[]' fields when a reference is provided
    multipart = []
    multipart.append(('image[]', ("input.png", image_bytes, 'image/png')))
    if reference_bytes is not None:
        multipart.append(('image[]', (reference_name, reference_bytes, 'image/png')))
    multipart.append(('prompt', (None, prompt)))
    multipart.append(('size', (None, size)))
    headers = {
        'api-key': cfg.api_key,
    }
    resp = requests.post(url, files=multipart, headers=headers, timeout=120)
    if resp.status_code != 200:
        return None
    data = resp.json()
    try:
        b64 = data['data'][0]['b64_json']
        return base64.b64decode(b64)
    except Exception:
        return None


