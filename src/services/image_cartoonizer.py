import cv2
import numpy as np
from typing import Tuple


def cartoonize_bgr_image(image_bgr: np.ndarray) -> np.ndarray:
    """Simple cartoon effect using bilateral filter + edge detection.

    Input/Output: OpenCV BGR image.
    """
    # Smooth color regions
    num_bilateral = 5
    img_color = image_bgr
    for _ in range(num_bilateral):
        img_color = cv2.bilateralFilter(img_color, d=9, sigmaColor=75, sigmaSpace=75)

    # Edge detection
    img_gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    img_blur = cv2.medianBlur(img_gray, 7)
    edges = cv2.adaptiveThreshold(img_blur, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                                  cv2.THRESH_BINARY, blockSize=9, C=2)
    edges = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)

    # Combine color image with edges
    cartoon = cv2.bitwise_and(img_color, edges)
    return cartoon


def encode_png(image_bgr: np.ndarray) -> bytes:
    success, buf = cv2.imencode('.png', image_bgr)
    if not success:
        raise RuntimeError("Failed to encode PNG")
    return buf.tobytes()


