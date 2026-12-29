
import numpy as np


# ==========================================
# 1. RELATIVE LUMINANCE
# ==========================================

def calculate_luminance(rgb):

    rgb = np.asarray(rgb, dtype=float)

    rgb = np.clip(rgb, 0, 255) / 255.0

    rgb = np.where(
        rgb <= 0.04045,
        rgb / 12.92,
        ((rgb + 0.055) / 1.055) ** 2.4
    )

    return float(
        0.2126 * rgb[0]
        + 0.7152 * rgb[1]
        + 0.0722 * rgb[2]
    )


# ==========================================
# 2. CONTRAST RATIO
# ==========================================

def calculate_contrast(foreground, background):

    lum1 = calculate_luminance(foreground)
    lum2 = calculate_luminance(background)

    lighter = max(lum1, lum2)
    darker = min(lum1, lum2)

    return (lighter + 0.05) / (darker + 0.05)


# ==========================================
# 3. SAFE IMAGE REGION
# ==========================================

def extract_region(image_array, x1, y1, x2, y2):

    height, width = image_array.shape[:2]

    x1 = max(0, min(width, x1))
    x2 = max(0, min(width, x2))

    y1 = max(0, min(height, y1))
    y2 = max(0, min(height, y2))

    if x2 <= x1 or y2 <= y1:
        return None

    return image_array[y1:y2, x1:x2]


# ==========================================
# 4. ESTIMATE CONTRAST
# ==========================================

def estimate_contrast(box, image_array):

    image_array = np.asarray(image_array)

    if image_array.ndim != 3 or image_array.shape[2] < 3:
        return None

    points = np.asarray(box, dtype=float)

    if points.ndim != 2 or points.shape[0] < 3:
        return None

    if not np.all(np.isfinite(points)):
        return None

    x1 = int(np.floor(points[:, 0].min()))
    y1 = int(np.floor(points[:, 1].min()))

    x2 = int(np.ceil(points[:, 0].max()))
    y2 = int(np.ceil(points[:, 1].max()))

    height, width = image_array.shape[:2]

    x1 = max(0, x1)
    y1 = max(0, y1)

    x2 = min(width, x2)
    y2 = min(height, y2)

    if x2 - x1 < 3 or y2 - y1 < 3:
        return None

    crop = image_array[y1:y2, x1:x2, :3]

    if crop.size == 0:
        return None

    # Estimate surrounding background

    margin = 5

    border_regions = [
        extract_region(
            image_array, x1, max(0, y1-margin),
            x2, y1
        ),
        extract_region(
            image_array, x1, y2,
            x2, min(height, y2+margin)
        ),
        extract_region(
            image_array, max(0, x1-margin),
            y1, x1, y2
        ),
        extract_region(
            image_array, x2, y1,
            min(width, x2+margin), y2
        )
    ]

    border_regions = [
        region.reshape(-1, 3)
        for region in border_regions
        if region is not None and region.size > 0
    ]

    if not border_regions:
        return None

    border = np.concatenate(border_regions)

    background = np.median(
        border.astype(float),
        axis=0
    )

    # Estimate foreground pixels

    distances = np.linalg.norm(
        crop.astype(float) - background,
        axis=2
    )

    text_pixels = crop[
        distances > 35
    ]

    if len(text_pixels) < 3:
        return None

    foreground = np.median(
        text_pixels.astype(float),
        axis=0
    )

    ratio = calculate_contrast(
        foreground,
        background
    )

    return round(float(ratio), 2)


# ==========================================
# 5. ANALYZE CONTRAST
# ==========================================

def analyze_contrast(ocr_results, image_array):

    findings = []

    for box, text, confidence in ocr_results:

        ratio = estimate_contrast(
            box,
            image_array
        )

        if ratio is None:
            status = "Unable to estimate"

        elif ratio >= 4.5:
            status = "Estimated normal-text threshold met"

        elif ratio >= 3:
            status = "Estimated large-text threshold met"

        else:
            status = "Potential low contrast"

        findings.append({

            "Text": text,

            "OCR Confidence": round(
                float(confidence), 3
            ),

            "Estimated Contrast": (
                ratio if ratio is not None else "N/A"
            ),

            "Contrast Status": status

        })

    return findings
