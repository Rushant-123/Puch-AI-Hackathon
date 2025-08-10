## Complaint Tools with Funny Cartoon Emails

This service receives complaints (roads, water, electricity) and emails the relevant authority. If an image is provided, it can generate a funny cartoon version using Azure OpenAI image edits, optionally guided by a style reference (e.g., a mascot), and attaches both the cartoon and the original to the email.

### Features
- Department tools: `road_complaint`, `water_complaint`, `electricity_complaint`
- Email sending via SMTP with on-the-fly proxy From addresses (plus-addressing)
- Azure OpenAI image-to-image cartoonization with optional style reference
- OpenCV cartoon fallback when Azure image edit is not available
- Witty caption generation via Azure OpenAI Chat
- Attach both cartoonized image and original photo

### Requirements
- Python 3.9+
- Dependencies:
  - see `requirements.txt` (OpenCV, OpenAI SDK, uvicorn, etc.)

Install:
```bash
pip install -r requirements.txt
```

### Environment Variables
SMTP configuration:
```bash
export SMTP_HOST="smtp.example.com"
export SMTP_PORT="587"          # STARTTLS
export SMTP_USERNAME="[email protected]"
export SMTP_PASSWORD="your_password_or_app_password"
export SMTP_USE_TLS="true"       # default true

# Proxy/From address generation
export PROXY_BASE_EMAIL="[email protected]"  # mailbox that supports plus-addressing
export PROXY_MODE="plus"                 # or "none" to use SMTP_USERNAME as From
export PROXY_DISPLAY_NAME="City Complaints Mailer"
```

Azure OpenAI (chat for captions):
```bash
export AZURE_OPENAI_ENDPOINT="https://<your-resource>.cognitiveservices.azure.com"
export AZURE_OPENAI_API_KEY="<api-key>"
export AZURE_OPENAI_DEPLOYMENT="<chat-deployment>"  # e.g., gpt-4o, gpt-4.1-mini
```

Azure OpenAI (image edit for cartoonization):
```bash
export AZURE_OPENAI_IMAGE_ENDPOINT="https://<your-resource>.cognitiveservices.azure.com"  # base endpoint only
export AZURE_OPENAI_IMAGE_DEPLOYMENT="gpt-image-1"                                      # your image deployment name
export AZURE_OPENAI_IMAGE_API_VERSION="2025-04-01-preview"
```

### Run the Server
```bash
python src/server.py
```
The server registers MCP tools for roads, water, and electricity complaints.

### Tool Signatures (high-level)
- Road:
```python
road_complaint(
  location: str,
  description: str,
  authority_email: str,
  reporter_email: str | None = None,
  image_path: str | None = None,
  reference_image_path: str | None = None,
  humor_scene_hint: str | None = None,
) -> str
```

- Water and Electricity expose the same optional image parameters and behavior.

Behavior when `image_path` is provided:
- Try Azure OpenAI image edit to create a funny cartoon version (uses optional `reference_image_path` and `humor_scene_hint` to steer style and scene). If unavailable, fallback to OpenCV cartoon.
- Generate a witty one-liner caption via Azure OpenAI chat.
- Email attaches: `pothole_cartoon.png` (or department-specific name) + original image file.

### Example (direct function call)
```bash
PYTHONPATH=$(pwd)/src \
python - <<'PY'
from tools.road_complaint import road_complaint
print(road_complaint(
  location="Andheri-Kurla Rd, Mumbai",
  description="Large potholes and waterlogging across lanes",
  authority_email="[email protected]",
  reporter_email="[email protected]",
  image_path="/absolute/path/to/road.jpg",
  reference_image_path="/absolute/path/to/style_ref.png",
  humor_scene_hint="Character small, slipping near a puddle; add 'sad meow meow' bubble",
))
PY
```

### Notes
- Attachments are built in-memory for sending; the service does not persist images to disk.
- For Gmail senders, use 2FA + App Password. For production, consider a custom domain with a transactional ESP (SES/SendGrid/Mailgun) and SPF/DKIM/DMARC for better deliverability.

### Troubleshooting
- Azure image edits returning errors: verify deployment name, API key, endpoint, and API version; ensure the deployment supports image edits.
- SMTP login issues: verify host/port/auth, ensure port 587 egress is allowed.


