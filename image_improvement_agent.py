
import numpy as np
from PIL import Image, ImageEnhance, ImageOps


def generate_improved_image(image):

    # Convert image to RGB
    image = image.convert("RGB")

    # Improve contrast
    image = ImageOps.autocontrast(image, cutoff=1)

    # Improve sharpness
    sharpness = ImageEnhance.Sharpness(image)
    image = sharpness.enhance(1.3)

    # Slightly improve brightness
    brightness = ImageEnhance.Brightness(image)
    image = brightness.enhance(1.05)

    return image
