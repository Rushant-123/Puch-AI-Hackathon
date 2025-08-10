from typing import Optional

from mcp.server.fastmcp import tool

from services.mailer import send_department_email
from services.image_cartoonizer import cartoonize_bgr_image, encode_png
from services.captioner import generate_witty_caption
from services.azure_image import cartoonize_image_bytes
import cv2
import os


@tool()
def electricity_complaint(
    location: str,
    description: str,
    authority_email: str,
    reporter_email: Optional[str] = None,
    image_path: Optional[str] = None,
    reference_image_path: Optional[str] = None,
    humor_scene_hint: Optional[str] = None,
) -> str:
    """Send an electricity complaint email to the relevant authority, with optional GPT-cartoonized attachment."""

    subject = f"Electricity Complaint - {location}"
    body = (
        f"Department: Electricity\n"
        f"Location: {location}\n\n"
        f"Details:\n{description}\n"
    )

    attachments = []
    if image_path:
        img = cv2.imread(image_path)
        if img is not None:
            ok, base_buf = cv2.imencode('.png', img)
            ref_bytes = None
            if reference_image_path:
                ref = cv2.imread(reference_image_path)
                if ref is not None:
                    okr, rbuf = cv2.imencode('.png', ref)
                    if okr:
                        ref_bytes = rbuf.tobytes()
            gpt_png = cartoonize_image_bytes(
                base_buf.tobytes() if ok else None,
                reference_bytes=ref_bytes,
                reference_name="reference.png",
                scene_hint=humor_scene_hint,
            ) if ok else None
            if gpt_png:
                png_bytes = gpt_png
            else:
                cartoon = cartoonize_bgr_image(img)
                png_bytes = encode_png(cartoon)

            caption = generate_witty_caption(location, description)
            body += f"\nCaption: {caption}\n"
            attachments.append(("electricity_issue_cartoon.png", png_bytes, "image/png"))
            try:
                with open(image_path, "rb") as f:
                    original_bytes = f.read()
                attachments.append((os.path.basename(image_path), original_bytes, None))
            except Exception:
                pass

    result = send_department_email(
        department="electricity",
        to_emails=[authority_email],
        subject=subject,
        body_text=body,
        context=location,
        reply_to=reporter_email,
        attachments=attachments or None,
    )

    if result.get("status") == "sent":
        return f"Email sent from {result['from_email']} to {authority_email}"
    else:
        return f"Failed to send email: {result.get('error')}"


