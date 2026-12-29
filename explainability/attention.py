"""
Image-based saliency heatmap (edges, brightness and texture).
Uses only the original image. It does not use the AI model's output or
attention, so it does not show what the model looked at.
Works entirely on CPU regardless of VRAM usage.
"""

import numpy as np
import cv2
import logging
import os
from PIL import Image
from django.conf import settings

logger = logging.getLogger(__name__)


def generate_attention_heatmap(diagnosis) -> str | None:
    """
    Generate a saliency heatmap for a diagnosis.
    Uses edge density + high-frequency region analysis on the medical image.
    Highlights regions with the most texture/detail, not disease.

    Args:
        diagnosis: Diagnosis model instance

    Returns:
        Relative path to saved heatmap image, or None on failure
    """
    try:
        image_path = diagnosis.image.image_file.path
        modality = diagnosis.image.modality

        # Load image
        image = Image.open(image_path).convert('RGB')
        orig_np = np.array(image)
        h, w = orig_np.shape[:2]

        # Convert to grayscale for analysis
        gray = cv2.cvtColor(orig_np, cv2.COLOR_RGB2GRAY).astype(np.float32)

        # --- Saliency map based on modality ---
        saliency = _compute_saliency(gray, modality)

        # Normalize to 0-1
        saliency = (saliency - saliency.min()) / (saliency.max() - saliency.min() + 1e-8)

        # Resize to original image size
        saliency_resized = cv2.resize(saliency, (w, h))

        # Apply Gaussian blur to smooth the heatmap
        saliency_smooth = cv2.GaussianBlur(saliency_resized, (51, 51), 0)
        saliency_smooth = (saliency_smooth - saliency_smooth.min()) / (saliency_smooth.max() - saliency_smooth.min() + 1e-8)

        # Apply colormap
        heatmap_uint8 = (saliency_smooth * 255).astype(np.uint8)
        heatmap_color = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
        heatmap_rgb = cv2.cvtColor(heatmap_color, cv2.COLOR_BGR2RGB)

        # Blend with original
        overlay = cv2.addWeighted(orig_np, 0.55, heatmap_rgb, 0.45, 0)

        # Add legend bar at bottom
        overlay = _add_legend(overlay)

        # Save
        save_dir = os.path.join(settings.MEDIA_ROOT, 'heatmaps')
        os.makedirs(save_dir, exist_ok=True)
        filename = f'heatmap_diag_{diagnosis.pk}.jpg'
        save_path = os.path.join(save_dir, filename)

        Image.fromarray(overlay).save(save_path, quality=92)
        logger.info(f"Heatmap saved: {save_path}")

        return f'heatmaps/{filename}'

    except Exception as e:
        logger.error(f"Heatmap generation failed: {e}")
        return None


def _compute_saliency(gray: np.ndarray, modality: str) -> np.ndarray:
    """
    Compute saliency map tailored to each imaging modality.
    """
    h, w = gray.shape[:2]

    if modality == 'chest_xray':
        # Chest X-ray: highlight opacities and consolidations
        # Use Laplacian (edge density) + local variance
        lap = cv2.Laplacian(gray, cv2.CV_32F, ksize=3)
        lap = np.abs(lap)

        # Local standard deviation (texture richness)
        blur = cv2.GaussianBlur(gray, (15, 15), 0)
        diff = np.abs(gray - blur)

        saliency = lap * 0.5 + diff * 0.5

        # Boost lung field region (center strip)
        mask = np.zeros_like(saliency)
        mask[int(h * 0.1):int(h * 0.85), int(w * 0.05):int(w * 0.95)] = 1.0
        saliency = saliency * (0.3 + 0.7 * mask)

    elif modality == 'brain_mri':
        # Brain MRI: highlight asymmetries and high intensity regions
        # Canny edges for lesion boundaries
        edges = cv2.Canny(gray.astype(np.uint8), 30, 100).astype(np.float32)

        # High intensity regions (bright lesions/tumors)
        _, bright = cv2.threshold(gray, np.percentile(gray, 85), 255, cv2.THRESH_BINARY)
        bright = bright.astype(np.float32)

        # Local variance
        blur = cv2.GaussianBlur(gray, (9, 9), 0)
        variance = np.abs(gray - blur)

        saliency = edges * 0.3 + bright * 0.4 + variance * 0.3

    elif modality == 'skin_lesion':
        # Skin lesion: highlight the lesion border and color variation
        # Gradient magnitude
        sobelx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
        sobely = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
        gradient = np.sqrt(sobelx ** 2 + sobely ** 2)

        # Center-weighted (lesion usually in center)
        cy, cx = gray.shape[0] // 2, gray.shape[1] // 2
        y, x = np.ogrid[:gray.shape[0], :gray.shape[1]]
        center_weight = 1.0 - np.sqrt(((x - cx) / cx) ** 2 + ((y - cy) / cy) ** 2).clip(0, 1) * 0.5

        saliency = gradient * center_weight

    else:
        # Generic: Laplacian edge map
        saliency = np.abs(cv2.Laplacian(gray, cv2.CV_32F, ksize=3))

    return saliency


def _add_legend(image_np: np.ndarray) -> np.ndarray:
    """Add a colorbar legend at the bottom of the heatmap."""
    h, w = image_np.shape[:2]
    bar_height = max(18, h // 25)

    # Create gradient bar: blue → green → red
    bar = np.linspace(0, 255, w, dtype=np.uint8).reshape(1, -1)
    bar = np.repeat(bar, bar_height, axis=0)
    bar_color = cv2.applyColorMap(bar, cv2.COLORMAP_JET)
    bar_rgb = cv2.cvtColor(bar_color, cv2.COLOR_BGR2RGB)

    # Add labels
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = max(0.3, w / 1200)
    cv2.putText(bar_rgb, 'Low', (4, bar_height - 4), font, scale, (255, 255, 255), 1)
    cv2.putText(bar_rgb, 'High', (w - 35, bar_height - 4), font, scale, (255, 255, 255), 1)

    return np.vstack([image_np, bar_rgb])