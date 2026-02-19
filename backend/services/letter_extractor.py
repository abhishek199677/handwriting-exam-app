"""
Letter Extractor — Approach 2: Cut & Stitch
============================================
Extracts individual handwritten characters from uploaded photos.
Each unique character (a-z, A-Z, 0-9, punctuation) is cropped,
cleaned, and saved as a transparent PNG.
When generating the PDF, these real character images are placed
one by one to form words and sentences.
"""

from PIL import Image, ImageOps, ImageFilter, ImageEnhance
import numpy as np
import os
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import base64
from io import BytesIO


CHAR_CACHE_DIR = Path("char_cache")
CHAR_CACHE_DIR.mkdir(parents=True, exist_ok=True)


class LetterExtractor:

    def __init__(self):
        self.char_map: Dict[str, List[str]] = {}  # char -> list of image paths
        self.metadata: Dict = {}

    # ------------------------------------------------------------------
    # PUBLIC: build character library from uploaded handwriting images
    # ------------------------------------------------------------------

    def build_library(self, session_id: str, image_paths: List[str],
                      labeled_chars: Dict[str, str]) -> Dict:
        """
        Main entry point.
        labeled_chars: {"region_id": "a"} — which crop belongs to which letter.
        Returns stats about extracted characters.
        """
        session_dir = CHAR_CACHE_DIR / session_id
        session_dir.mkdir(exist_ok=True)

        extracted = {}
        for img_path in image_paths:
            chars = self._extract_from_image(img_path, session_dir)
            for cid, path in chars.items():
                extracted[cid] = path

        # Save metadata
        meta_path = session_dir / "metadata.json"
        with open(meta_path, "w") as f:
            json.dump({"extracted": extracted, "labeled": labeled_chars}, f)

        self.metadata[session_id] = {
            "session_dir": str(session_dir),
            "char_count": len(extracted)
        }
        return {"session_dir": str(session_dir), "char_count": len(extracted)}

    def get_char_image(self, session_id: str, char: str) -> Optional[Image.Image]:
        """Get a PIL Image for a specific character from the library."""
        session_dir = CHAR_CACHE_DIR / session_id
        char_file = session_dir / f"char_{ord(char):03d}_0.png"
        if char_file.exists():
            return Image.open(char_file).convert("RGBA")
        # Try any variant
        for f in session_dir.glob(f"char_{ord(char):03d}_*.png"):
            return Image.open(f).convert("RGBA")
        return None

    # ------------------------------------------------------------------
    # CORE: segment characters from a single image
    # ------------------------------------------------------------------

    def _extract_from_image(self, image_path: str,
                             out_dir: Path) -> Dict[str, str]:
        """
        Uses connected-component analysis to find individual characters.
        Returns dict of {region_id: saved_path}.
        """
        img = Image.open(image_path).convert("RGB")
        img = self._preprocess(img)

        # Convert to numpy for component analysis
        gray = np.array(img.convert("L"))
        binary = self._binarize(gray)

        # Find connected components (each = one character)
        components = self._find_components(binary)

        # Filter by likely character size
        h, w = binary.shape
        min_area = (h * w) * 0.0001
        max_area = (h * w) * 0.05
        char_components = [
            c for c in components
            if min_area < c["area"] < max_area
            and 0.1 < c["aspect"] < 10
        ]

        # Sort left-to-right, top-to-bottom (reading order)
        char_components.sort(key=lambda c: (c["row_band"], c["x"]))

        saved = {}
        for i, comp in enumerate(char_components):
            region_id = f"region_{i:04d}"
            crop = self._extract_char_image(img, binary, comp)
            if crop is not None:
                out_path = out_dir / f"{region_id}.png"
                crop.save(str(out_path), "PNG")
                saved[region_id] = str(out_path)

        return saved

    def _preprocess(self, img: Image.Image) -> Image.Image:
        """Clean up the image — deskew, enhance contrast."""
        # Resize to standard DPI equivalent
        w, h = img.size
        if w > 2000:
            ratio = 2000 / w
            img = img.resize((2000, int(h * ratio)), Image.LANCZOS)

        # Enhance contrast
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(1.8)

        enhancer = ImageEnhance.Sharpness(img)
        img = enhancer.enhance(1.5)

        return img

    def _binarize(self, gray: np.ndarray) -> np.ndarray:
        """Convert grayscale to binary (ink = 1, paper = 0)."""
        # Adaptive threshold using local mean
        from PIL import Image as PILImage
        pil = PILImage.fromarray(gray)

        # Use Otsu-like threshold
        threshold = int(np.mean(gray) * 0.85)
        binary = (gray < threshold).astype(np.uint8)
        return binary

    def _find_components(self, binary: np.ndarray) -> List[Dict]:
        """Find connected components using flood fill."""
        from PIL import Image as PILImage

        labeled = np.zeros_like(binary, dtype=np.int32)
        current_label = 0
        components = []

        h, w = binary.shape

        for y in range(h):
            for x in range(w):
                if binary[y, x] == 1 and labeled[y, x] == 0:
                    current_label += 1
                    pixels = self._flood_fill(binary, labeled, x, y,
                                              current_label, w, h)
                    if pixels:
                        xs = [p[0] for p in pixels]
                        ys = [p[1] for p in pixels]
                        x1, x2 = min(xs), max(xs)
                        y1, y2 = min(ys), max(ys)
                        bw = x2 - x1 + 1
                        bh = y2 - y1 + 1
                        components.append({
                            "label": current_label,
                            "x": x1, "y": y1,
                            "w": bw, "h": bh,
                            "area": len(pixels),
                            "aspect": bw / max(bh, 1),
                            "row_band": y1 // 40,  # group into lines
                            "pixels": pixels
                        })
        return components

    def _flood_fill(self, binary, labeled, sx, sy, label, w, h):
        """BFS flood fill to collect connected pixels."""
        stack = [(sx, sy)]
        pixels = []
        while stack:
            x, y = stack.pop()
            if x < 0 or x >= w or y < 0 or y >= h:
                continue
            if binary[y, x] == 0 or labeled[y, x] != 0:
                continue
            labeled[y, x] = label
            pixels.append((x, y))
            # Limit to avoid infinite loops on large blobs
            if len(pixels) > 5000:
                break
            stack.extend([(x+1,y),(x-1,y),(x,y+1),(x,y-1)])
        return pixels

    def _extract_char_image(self, orig: Image.Image, binary: np.ndarray,
                             comp: Dict) -> Optional[Image.Image]:
        """Crop character region with padding, transparent background."""
        pad = 4
        x1 = max(0, comp["x"] - pad)
        y1 = max(0, comp["y"] - pad)
        x2 = min(orig.width, comp["x"] + comp["w"] + pad)
        y2 = min(orig.height, comp["y"] + comp["h"] + pad)

        if x2 - x1 < 3 or y2 - y1 < 3:
            return None

        crop = orig.crop((x1, y1, x2, y2)).convert("RGBA")

        # Make white/light background transparent
        data = np.array(crop)
        r, g, b, a = data[:,:,0], data[:,:,1], data[:,:,2], data[:,:,3]
        # Pixels brighter than threshold → transparent
        bright = (r > 180) & (g > 180) & (b > 180)
        data[bright, 3] = 0
        return Image.fromarray(data, "RGBA")


# ------------------------------------------------------------------
# SESSION-LEVEL LABEL MANAGER
# ------------------------------------------------------------------

class CharacterLibrary:
    """
    Manages per-session character libraries.
    Maps extracted region crops to actual characters via user labeling
    or GPT-4 Vision OCR.
    """

    def __init__(self):
        self.sessions: Dict[str, Dict] = {}

    def save_crops_for_labeling(self, session_id: str,
                                 image_paths: List[str]) -> List[Dict]:
        """
        Extract all character regions and return them as base64 images
        so the frontend can show them for labeling.
        """
        extractor = LetterExtractor()
        session_dir = CHAR_CACHE_DIR / session_id
        session_dir.mkdir(exist_ok=True)

        all_regions = []
        for img_path in image_paths:
            regions = extractor._extract_from_image(img_path, session_dir)
            for rid, path in regions.items():
                try:
                    with open(path, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode()
                    all_regions.append({
                        "region_id": rid,
                        "path": path,
                        "b64": b64
                    })
                except Exception:
                    pass

        self.sessions[session_id] = {
            "regions": {r["region_id"]: r["path"] for r in all_regions},
            "labels": {}
        }

        return all_regions

    def apply_labels(self, session_id: str, labels: Dict[str, str]):
        """
        labels: {"region_0001": "a", "region_0002": "b", ...}
        Copies labeled crops to char_NNN_variant.png naming.
        """
        if session_id not in self.sessions:
            return

        session_dir = CHAR_CACHE_DIR / session_id
        char_counts: Dict[str, int] = {}

        for region_id, char in labels.items():
            src = self.sessions[session_id]["regions"].get(region_id)
            if not src or not os.path.exists(src):
                continue

            # GPT sometimes returns multi-char strings — take only first char
            if not char or not isinstance(char, str):
                continue
            char = char.strip()
            if len(char) == 0:
                continue
            char = char[0]  # take only the first character

            char_code = ord(char)
            variant = char_counts.get(char, 0)
            char_counts[char] = variant + 1

            dest = session_dir / f"char_{char_code:03d}_{variant}.png"
            try:
                img = Image.open(src)
                img.save(str(dest), "PNG")
            except Exception as e:
                print(f"Skipping region {region_id}: {e}")

        self.sessions[session_id]["labels"] = labels

        # Save label map
        label_path = session_dir / "labels.json"
        with open(label_path, "w") as f:
            json.dump(labels, f)

    def get_char_variants(self, session_id: str, char: str) -> List[Image.Image]:
        """Get all saved variants of a character."""
        session_dir = CHAR_CACHE_DIR / session_id
        char_code = ord(char)
        imgs = []
        for f in sorted(session_dir.glob(f"char_{char_code:03d}_*.png")):
            try:
                imgs.append(Image.open(f).convert("RGBA"))
            except Exception:
                pass
        return imgs

    def has_library(self, session_id: str) -> bool:
        session_dir = CHAR_CACHE_DIR / session_id
        label_path = session_dir / "labels.json"
        return label_path.exists()

    def load_library(self, session_id: str):
        session_dir = CHAR_CACHE_DIR / session_id
        label_path = session_dir / "labels.json"
        if label_path.exists():
            with open(label_path) as f:
                labels = json.load(f)
            if session_id not in self.sessions:
                self.sessions[session_id] = {"regions": {}, "labels": labels}


# Singleton
char_library = CharacterLibrary()
