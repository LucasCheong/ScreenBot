"""Screen geometry helpers, coordinate transforms, and SSIM deduplication."""

from __future__ import annotations

import numpy as np
import cv2


def compute_ssim_fast(img1: np.ndarray, img2: np.ndarray) -> float:
    """Compute a fast approximate SSIM between two images using OpenCV.

    Both images must have the same shape. Returns a float in [0, 1].
    """
    if img1.shape != img2.shape:
        return 0.0

    # Convert to grayscale for faster comparison
    if len(img1.shape) == 3:
        g1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        g2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
    else:
        g1, g2 = img1, img2

    g1 = g1.astype(np.float64)
    g2 = g2.astype(np.float64)

    C1 = (0.01 * 255) ** 2
    C2 = (0.03 * 255) ** 2

    mu1 = cv2.GaussianBlur(g1, (11, 11), 1.5)
    mu2 = cv2.GaussianBlur(g2, (11, 11), 1.5)

    mu1_sq = mu1 ** 2
    mu2_sq = mu2 ** 2
    mu1_mu2 = mu1 * mu2

    sigma1_sq = cv2.GaussianBlur(g1 ** 2, (11, 11), 1.5) - mu1_sq
    sigma2_sq = cv2.GaussianBlur(g2 ** 2, (11, 11), 1.5) - mu2_sq
    sigma12 = cv2.GaussianBlur(g1 * g2, (11, 11), 1.5) - mu1_mu2

    ssim_map = ((2 * mu1_mu2 + C1) * (2 * sigma12 + C2)) / \
               ((mu1_sq + mu2_sq + C1) * (sigma1_sq + sigma2_sq + C2))

    return float(ssim_map.mean())


def region_to_absolute(bbox: tuple[int, int, int, int],
                       region_offset: tuple[int, int]) -> tuple[int, int, int, int]:
    """Convert capture-relative bbox (x1, y1, x2, y2) to screen-absolute coordinates."""
    ox, oy = region_offset
    return (bbox[0] + ox, bbox[1] + oy, bbox[2] + ox, bbox[3] + oy)


def bbox_center(bbox: tuple[int, int, int, int]) -> tuple[int, int]:
    """Get center point of a bounding box (x1, y1, x2, y2)."""
    return ((bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2)


def compute_iou(box1: tuple[int, int, int, int],
                box2: tuple[int, int, int, int]) -> float:
    """Compute IoU (Intersection over Union) between two bboxes (x1, y1, x2, y2)."""
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    if intersection == 0:
        return 0.0

    area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
    area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
    union = area1 + area2 - intersection

    return intersection / union if union > 0 else 0.0


def set_dpi_awareness():
    """Set DPI awareness on Windows for accurate screen coordinates."""
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass
