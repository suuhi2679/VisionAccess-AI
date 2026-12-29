import numpy as np


def calculate_overlap(box1, box2):

    points1 = np.array(box1)
    points2 = np.array(box2)

    x1_min = points1[:, 0].min()
    y1_min = points1[:, 1].min()
    x1_max = points1[:, 0].max()
    y1_max = points1[:, 1].max()

    x2_min = points2[:, 0].min()
    y2_min = points2[:, 1].min()
    x2_max = points2[:, 0].max()
    y2_max = points2[:, 1].max()

    overlap_width = max(
        0,
        min(x1_max, x2_max) - max(x1_min, x2_min)
    )

    overlap_height = max(
        0,
        min(y1_max, y2_max) - max(y1_min, y2_min)
    )

    intersection = overlap_width * overlap_height

    area1 = (x1_max - x1_min) * (y1_max - y1_min)
    area2 = (x2_max - x2_min) * (y2_max - y2_min)

    smaller_area = min(area1, area2)

    if smaller_area <= 0:
        return 0

    return intersection / smaller_area


def analyze_layout(ocr_results, image_width, image_height):

    findings = []

    for index, result in enumerate(ocr_results):

        box, text, confidence = result

        for other_index in range(index + 1, len(ocr_results)):

            other_box, other_text, other_confidence = ocr_results[other_index]

            overlap = calculate_overlap(box, other_box)

            if overlap > 0.20:

                findings.append({
                    "Issue": "Possible text overlap",
                    "Text": f"{text} / {other_text}",
                    "Details": f"Bounding-box overlap: {overlap:.2f}"
                })

    return findings
