"""Full-bleed wallpapers. Keep grayscale until the overlay has been composed."""
from pathlib import Path
from functools import lru_cache

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

PHOTOS = Path(__file__).resolve().parent / 'photos'
PANEL_ART = (400, 240)
PHOTO_LOCATIONS = (
    'Battery East', 'Alamo Square', 'Twin Peaks', 'Mori Point from Rockaway Beach',
    'Point Reyes Headlands', 'Muir Woods National Monument', 'San Francisco Waterfront',
)
# Each camera frame gets an individual focus point and contrast curve.
PHOTO_STYLES = (
    ('golden-gate.jpg', (0.50, 0.40), 1.36),
    ('painted-ladies.jpg', (0.48, 0.50), 1.32),
    ('sutro-tower.jpg', (0.50, 0.16), 1.27),
    ('pacifica.jpg', (0.50, 0.42), 1.30),
    ('point-reyes.jpg', (0.48, 0.35), 1.30),
    ('muir-woods.jpg', (0.50, 0.86), 1.26),
    ('bay-bridge.jpg', (0.65, 0.40), 1.30),
)


@lru_cache(maxsize=7)
def photo_scene(index: int) -> Image.Image:
    filename, centering, contrast = PHOTO_STYLES[index]
    with Image.open(PHOTOS / filename) as source:
        oriented = ImageOps.exif_transpose(source)
        gray = oriented.convert('L')
        if filename == 'sutro-tower.jpg':
            gray = Image.blend(gray, oriented.convert('RGB').getchannel('B'), 0.50)
        crop = ImageOps.fit(gray, PANEL_ART, method=Image.Resampling.LANCZOS,
                            centering=centering)
    crop = ImageOps.autocontrast(crop, cutoff=(1, 1))
    crop = ImageEnhance.Contrast(crop).enhance(contrast)
    return crop.filter(ImageFilter.UnsharpMask(radius=1.1, percent=115, threshold=3))
