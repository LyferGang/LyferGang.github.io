#!/usr/bin/env python3
"""
Blueprint Image Preprocessing

Enterprise-grade image preprocessing for optimal vision model performance.
Handles PDF conversion, deskewing, enhancement, and OCR augmentation.
"""

import base64
import io
import logging
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any
import numpy as np

# Optional dependencies - graceful degradation if not installed
try:
    from PIL import Image, ImageEnhance, ImageFilter
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False

try:
    from pdf2image import convert_from_path
    HAS_PDF2IMAGE = True
except ImportError:
    HAS_PDF2IMAGE = False

try:
    import pytesseract
    HAS_TESSERACT = True
except ImportError:
    HAS_TESSERACT = False

logger = logging.getLogger("botwave.preprocessors")


@dataclass
class ProcessedImage:
    """Result of image preprocessing."""
    base64: str
    format: str
    width: int
    height: int
    dpi: int
    ocr_text: Optional[str] = None
    scale_detected: Optional[str] = None
    dimensions: Optional[List[Dict[str, Any]]] = None
    preprocessing_applied: List[str] = None

    def __post_init__(self):
        if self.preprocessing_applied is None:
            self.preprocessing_applied = []


class BlueprintPreprocessor:
    """
    Preprocessor for construction blueprints and job site photos.

    Features:
    - PDF to image conversion
    - DPI standardization (300 DPI for accuracy)
    - Deskewing for scanned documents
    - Contrast enhancement
    - OCR text extraction
    - Dimension pattern recognition
    """

    TARGET_DPI = 300
    MAX_DIMENSION = 4096  # Max pixels for vision models
    JPEG_QUALITY = 95

    def __init__(self):
        self.has_pil = HAS_PIL
        self.has_cv2 = HAS_CV2
        self.has_pdf2image = HAS_PDF2IMAGE
        self.has_tesseract = HAS_TESSERACT

        # Log available capabilities
        capabilities = []
        if self.has_pil:
            capabilities.append("PIL")
        if self.has_cv2:
            capabilities.append("OpenCV")
        if self.has_pdf2image:
            capabilities.append("PDF2Image")
        if self.has_tesseract:
            capabilities.append("Tesseract OCR")

        logger.info(f"BlueprintPreprocessor initialized with: {', '.join(capabilities) or 'none'}")

        if not self.has_pil:
            logger.warning("PIL not available - preprocessing will be limited")

    async def process(
        self,
        image_data: bytes,
        filename: str,
        extract_ocr: bool = True,
        detect_scale: bool = True,
    ) -> ProcessedImage:
        """
        Process an image for vision model analysis.

        Args:
            image_data: Raw image or PDF bytes
            filename: Original filename (for type detection)
            extract_ocr: Whether to run OCR extraction
            detect_scale: Whether to detect scale annotations

        Returns:
            ProcessedImage with base64 and metadata
        """
        if not self.has_pil:
            # Fallback: just base64 encode
            return self._basic_process(image_data, filename)

        preprocessing_applied = []

        # Step 1: Convert PDF if needed
        if filename.lower().endswith('.pdf'):
            image = await self._pdf_to_image(image_data)
            preprocessing_applied.append("pdf_conversion")
        else:
            image = Image.open(io.BytesIO(image_data))

        original_size = image.size

        # Step 2: Convert to RGB
        if image.mode != 'RGB':
            image = image.convert('RGB')
            preprocessing_applied.append("rgb_conversion")

        # Step 3: Standardize DPI
        if image.info.get('dpi'):
            current_dpi = image.info['dpi'][0]
            if current_dpi < self.TARGET_DPI:
                # Scale up to target DPI
                scale_factor = self.TARGET_DPI / current_dpi
                new_size = (
                    int(image.width * scale_factor),
                    int(image.height * scale_factor)
                )
                image = image.resize(new_size, Image.Resampling.LANCZOS)
                preprocessing_applied.append(f"dpi_upscale_{current_dpi}_to_{self.TARGET_DPI}")

        # Step 4: Deskew if needed
        if self.has_cv2:
            deskewed, skew_angle = self._deskew(image)
            if abs(skew_angle) > 0.5:
                image = deskewed
                preprocessing_applied.append(f"deskew_{skew_angle:.1f}deg")

        # Step 5: Enhance contrast
        image = self._enhance_contrast(image)
        preprocessing_applied.append("contrast_enhancement")

        # Step 6: Sharpen
        image = image.filter(ImageFilter.SHARPEN)
        preprocessing_applied.append("sharpen")

        # Step 7: Resize if too large for vision models
        if max(image.size) > self.MAX_DIMENSION:
            ratio = self.MAX_DIMENSION / max(image.size)
            new_size = (int(image.width * ratio), int(image.height * ratio))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
            preprocessing_applied.append(f"resize_to_{new_size[0]}x{new_size[1]}")

        # Step 8: OCR extraction
        ocr_text = None
        dimensions = None
        scale_detected = None

        if extract_ocr and self.has_tesseract:
            ocr_text, dimensions = self._extract_text_and_dimensions(image)
            preprocessing_applied.append("ocr_extraction")

            if dimensions and detect_scale:
                scale_detected = self._detect_scale_from_dimensions(dimensions, ocr_text)
                if scale_detected:
                    preprocessing_applied.append("scale_detection")

        # Step 9: Convert to base64
        buffered = io.BytesIO()
        image.save(buffered, format="JPEG", quality=self.JPEG_QUALITY)
        img_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')

        return ProcessedImage(
            base64=img_base64,
            format="JPEG",
            width=image.width,
            height=image.height,
            dpi=self.TARGET_DPI,
            ocr_text=ocr_text,
            scale_detected=scale_detected,
            dimensions=dimensions,
            preprocessing_applied=preprocessing_applied,
        )

    def _basic_process(self, image_data: bytes, filename: str) -> ProcessedImage:
        """Fallback processing when PIL is not available."""
        img_base64 = base64.b64encode(image_data).decode('utf-8')

        return ProcessedImage(
            base64=img_base64,
            format=Path(filename).suffix.lstrip('.') or "unknown",
            width=0,
            height=0,
            dpi=0,
            preprocessing_applied=["base64_only"],
        )

    async def _pdf_to_image(self, pdf_data: bytes) -> Image.Image:
        """Convert PDF to image."""
        if not self.has_pdf2image:
            raise ImportError("pdf2image required for PDF processing. Install: pip install pdf2image")

        # Write to temp file
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            tmp.write(pdf_data)
            tmp_path = tmp.name

        try:
            # Convert first page at high DPI
            images = convert_from_path(
                tmp_path,
                dpi=self.TARGET_DPI,
                first_page=1,
                last_page=1,
            )

            if not images:
                raise ValueError("PDF conversion produced no images")

            return images[0]
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    def _deskew(self, image: Image.Image) -> Tuple[Image.Image, float]:
        """
        Deskew an image using Hough line detection.

        Returns:
            (deskewed_image, angle_in_degrees)
        """
        if not self.has_cv2:
            return image, 0.0

        # Convert PIL to OpenCV
        img_array = np.array(image)
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)

        # Detect edges
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)

        # Detect lines using Hough transform
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 100, minLineLength=100, maxLineGap=10)

        if lines is None or len(lines) == 0:
            return image, 0.0

        # Calculate angles
        angles = []
        for line in lines:
            x1, y1, x2, y2 = line[0]
            if x2 - x1 != 0:
                angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
                # Normalize to -45 to 45 degrees
                if abs(angle) < 45:
                    angles.append(angle)

        if not angles:
            return image, 0.0

        # Use median angle (robust to outliers)
        median_angle = np.median(angles)

        if abs(median_angle) < 0.5:
            return image, 0.0

        # Rotate image
        center = tuple(np.array(image.size) / 2)
        rot_mat = cv2.getRotationMatrix2D(center, median_angle, 1.0)
        rotated = cv2.warpAffine(
            img_array,
            rot_mat,
            image.size,
            borderValue=(255, 255, 255)
        )

        # Convert back to PIL
        deskewed = Image.fromarray(rotated)

        return deskewed, median_angle

    def _enhance_contrast(self, image: Image.Image) -> Image.Image:
        """Enhance image contrast for better vision model performance."""
        enhancer = ImageEnhance.Contrast(image)
        return enhancer.enhance(1.2)  # 20% boost

    def _extract_text_and_dimensions(self, image: Image.Image) -> Tuple[Optional[str], Optional[List[Dict[str, Any]]]]:
        """
        Extract text and dimension patterns using OCR.

        Returns:
            (full_text, list_of_dimensions)
        """
        if not self.has_tesseract:
            return None, None

        try:
            # OCR with configuration for blueprints
            custom_config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz\'\"-. '
            text = pytesseract.image_to_string(image, config=custom_config)

            # Extract dimensions using regex
            dimensions = self._parse_dimensions(text)

            return text, dimensions

        except Exception as e:
            logger.warning(f"OCR extraction failed: {e}")
            return None, None

    def _parse_dimensions(self, text: str) -> List[Dict[str, Any]]:
        """
        Parse dimension patterns from OCR text.

        Patterns:
        - 10'-6" or 10'6"
        - 10.5 ft
        - 120"
        - 3.2 m
        """
        import re

        dimensions = []

        # Pattern: 10'-6" or 10' 6"
        pattern1 = re.compile(r'(\d+)[\'\u2032]\s*-?\s*(\d+)["\u2033]?')
        for match in pattern1.finditer(text):
            feet = int(match.group(1))
            inches = int(match.group(2))
            total_inches = feet * 12 + inches
            dimensions.append({
                "type": "imperial_feet_inches",
                "raw": match.group(0),
                "feet": feet,
                "inches": inches,
                "total_inches": total_inches,
                "position": match.start(),
            })

        # Pattern: 120" (inches only)
        pattern2 = re.compile(r'(\d+)["\u2033]')
        for match in pattern2.finditer(text):
            inches = int(match.group(1))
            if not any(d["position"] == match.start() for d in dimensions):
                dimensions.append({
                    "type": "inches",
                    "raw": match.group(0),
                    "inches": inches,
                    "total_inches": inches,
                    "position": match.start(),
                })

        # Pattern: 10.5 ft or 10.5'
        pattern3 = re.compile(r'(\d+\.?\d*)\s*(?:ft|feet|\'\s)(?!\d)')
        for match in pattern3.finditer(text):
            feet = float(match.group(1))
            dimensions.append({
                "type": "feet_decimal",
                "raw": match.group(0),
                "feet": feet,
                "total_inches": feet * 12,
                "position": match.start(),
            })

        # Pattern: 3.2 m (meters)
        pattern4 = re.compile(r'(\d+\.?\d*)\s*m')
        for match in pattern4.finditer(text):
            meters = float(match.group(1))
            dimensions.append({
                "type": "meters",
                "raw": match.group(0),
                "meters": meters,
                "feet": meters * 3.28084,
                "position": match.start(),
            })

        return dimensions

    def _detect_scale_from_dimensions(
        self,
        dimensions: List[Dict[str, Any]],
        text: Optional[str]
    ) -> Optional[str]:
        """
        Detect scale notation from text.

        Common scales:
        - 1/4" = 1'-0"
        - 1/8" = 1'-0"
        - 1/2" = 1'-0"
        - 1" = 1'-0"
        """
        import re

        if not text:
            return None

        # Pattern: 1/4" = 1' or 1/4"=1'-0"
        scale_patterns = [
            r'(\d+/\d+)\s*["\u2033]?\s*=\s*(\d+[\'\u2032])',
            r'scale[:\s]+(\d+/\d+)',
            r'(\d+/\d+)\s*["\u2033]\s*scale',
        ]

        for pattern in scale_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(0)

        return None
