"""
Stitch PDF Generator v3 — Fixed character spacing & overlap
"""

from PIL import Image, ImageDraw, ImageFont
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import random
import json
import os
from datetime import date

A4_W_PX = 1240
A4_H_PX = 1754
DPI = 150

MARGIN_LEFT = 130
MARGIN_RIGHT = 80
MARGIN_TOP = 160
MARGIN_BOTTOM = 100
CONTENT_W = A4_W_PX - MARGIN_LEFT - MARGIN_RIGHT

CHAR_HEIGHT = 34          # target rendered height of each character (px)
LINE_SPACING = 62         # px between baselines
WORD_SPACE = 14           # px gap between words
LETTER_SPACE = 2          # px gap between letters within a word

CHAR_CACHE_DIR = Path("char_cache")


class StitchPDFGenerator:

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.session_dir = CHAR_CACHE_DIR / session_id
        self.char_cache: Dict[str, List[Image.Image]] = {}
        self._load_chars()

    # ------------------------------------------------------------------ #
    #  Load character images                                               #
    # ------------------------------------------------------------------ #

    def _load_chars(self):
        if not self.session_dir.exists():
            return
        label_path = self.session_dir / "labels.json"
        if not label_path.exists():
            return
        with open(label_path) as f:
            labels = json.load(f)

        for region_id, char in labels.items():
            char_code = ord(char)
            for fpath in sorted(self.session_dir.glob(f"char_{char_code:03d}_*.png")):
                img = Image.open(fpath).convert("RGBA")
                self.char_cache.setdefault(char, []).append(img)

    def has_enough_chars(self) -> bool:
        return len(self.char_cache) >= 10

    # ------------------------------------------------------------------ #
    #  Get one character image scaled + trimmed properly                  #
    # ------------------------------------------------------------------ #

    def _get_char_img(self, char: str) -> Optional[Image.Image]:
        """
        Returns a character image scaled to CHAR_HEIGHT with
        tight bounding box (no extra whitespace), ready to paste.
        """
        variants = self.char_cache.get(char, [])
        if not variants:
            alt = char.upper() if char.islower() else char.lower()
            variants = self.char_cache.get(alt, [])
        if not variants:
            return None

        img = random.choice(variants).copy()

        # ── Tight crop: remove transparent border ──────────────────────
        img = self._tight_crop(img)
        if img is None:
            return None

        # ── Scale so height = CHAR_HEIGHT ──────────────────────────────
        w, h = img.size
        if h == 0:
            return None
        scale = CHAR_HEIGHT / h
        new_w = max(1, int(w * scale))
        new_h = CHAR_HEIGHT
        img = img.resize((new_w, new_h), Image.LANCZOS)

        # ── Subtle random rotation (±1.5°) ─────────────────────────────
        angle = random.uniform(-1.5, 1.5)
        img = img.rotate(angle, expand=True, resample=Image.BICUBIC)

        # ── Re-tight-crop after rotation (rotation adds padding) ────────
        img = self._tight_crop(img)
        if img is None:
            return None

        return img

    def _tight_crop(self, img: Image.Image) -> Optional[Image.Image]:
        """Remove fully-transparent border around character."""
        arr = np.array(img)
        alpha = arr[:, :, 3]
        rows = np.any(alpha > 10, axis=1)
        cols = np.any(alpha > 10, axis=0)
        if not rows.any() or not cols.any():
            return None
        r0, r1 = np.where(rows)[0][[0, -1]]
        c0, c1 = np.where(cols)[0][[0, -1]]
        return Image.fromarray(arr[r0:r1+1, c0:c1+1])

    # ------------------------------------------------------------------ #
    #  Tint character to ink colour                                        #
    # ------------------------------------------------------------------ #

    def _tint(self, img: Image.Image,
               color: Tuple[int,int,int] = (20, 40, 150)) -> Image.Image:
        arr = np.array(img).copy().astype(np.float32)
        alpha = arr[:, :, 3]
        ink = alpha > 20

        brightness = 1.0 - (arr[:, :, 0] / 255.0)
        arr[ink, 0] = np.clip(color[0] * brightness[ink], 0, 255)
        arr[ink, 1] = np.clip(color[1] * brightness[ink], 0, 255)
        arr[ink, 2] = np.clip(color[2] * brightness[ink], 0, 255)

        return Image.fromarray(arr.astype(np.uint8), "RGBA")

    # ------------------------------------------------------------------ #
    #  Page factory                                                        #
    # ------------------------------------------------------------------ #

    def _new_page(self) -> Image.Image:
        page = Image.new("RGB", (A4_W_PX, A4_H_PX), (255, 255, 255))
        draw = ImageDraw.Draw(page)

        # Ruled lines
        y = MARGIN_TOP + LINE_SPACING
        while y < A4_H_PX - MARGIN_BOTTOM:
            draw.line([(MARGIN_LEFT - 10, y), (A4_W_PX - MARGIN_RIGHT, y)],
                      fill=(198, 216, 240), width=1)
            y += LINE_SPACING

        # Red margin
        draw.line([(MARGIN_LEFT - 2, MARGIN_TOP),
                   (MARGIN_LEFT - 2, A4_H_PX - MARGIN_BOTTOM)],
                  fill=(210, 70, 70), width=2)
        return page

    def _draw_header(self, page: Image.Image,
                      student_name: str, subject: str, exam_title: str):
        draw = ImageDraw.Draw(page)
        draw.rectangle([MARGIN_LEFT - 10, 18,
                         A4_W_PX - MARGIN_RIGHT, MARGIN_TOP + 5],
                        outline=(40, 40, 40), width=2)

        try:
            fnt_big  = ImageFont.truetype("arial.ttf", 22)
            fnt_med  = ImageFont.truetype("arial.ttf", 16)
            fnt_sm   = ImageFont.truetype("arial.ttf", 13)
        except Exception:
            fnt_big = fnt_med = fnt_sm = ImageFont.load_default()

        cx = A4_W_PX // 2
        draw.text((cx, 30), "KL UNIVERSITY — ONLINE EXAMINATION",
                  fill=(0, 0, 0), font=fnt_big, anchor="mt")
        draw.text((cx, 62), exam_title,
                  fill=(30, 30, 30), font=fnt_med, anchor="mt")

        draw.text((MARGIN_LEFT,  96), "Subject:", fill=(0,0,0), font=fnt_sm)
        draw.text((MARGIN_LEFT + 120, 96), subject, fill=(20,30,140), font=fnt_sm)
        draw.text((MARGIN_LEFT, 116), "Name:", fill=(0,0,0), font=fnt_sm)
        draw.text((MARGIN_LEFT + 120, 116), student_name, fill=(20,30,140), font=fnt_sm)
        draw.text((A4_W_PX//2 + 50,  96), "Sem: 2nd", fill=(20,30,140), font=fnt_sm)
        draw.text((A4_W_PX//2 + 50, 116),
                  f"Date: {date.today().strftime('%d/%m/%Y')}",
                  fill=(20,30,140), font=fnt_sm)

    # ------------------------------------------------------------------ #
    #  Core text renderer                                                  #
    # ------------------------------------------------------------------ #

    def _render_text(self, pages: List[Image.Image],
                      page: Image.Image, cur_y: int,
                      text: str, is_heading: bool = False) -> Tuple[Image.Image, List, int]:
        """
        Word-wrap `text` onto the page(s).
        Returns (current_page, pages, new_y).
        """
        char_h = int(CHAR_HEIGHT * 1.15) if is_heading else CHAR_HEIGHT
        ink = (15, 30, 130)  # blue ink

        words = text.split()
        # Pre-calculate pixel width of every word
        def word_width(w):
            total = 0
            for ch in w:
                ci = self._get_char_img(ch)
                total += (ci.width if ci else int(char_h * 0.55)) + LETTER_SPACE
            return total

        line_words = []
        line_px = 0

        def flush_line(lwords, ly, pg, pgs):
            """Place one line of words on the page."""
            if ly + char_h > A4_H_PX - MARGIN_BOTTOM:
                pgs.append(pg)
                pg = self._new_page()
                ly = MARGIN_TOP + LINE_SPACING

            cx = MARGIN_LEFT
            for wi, word in enumerate(lwords):
                for ch in word:
                    ci = self._get_char_img(ch)
                    if ci:
                        ci = self._tint(ci, ink)
                        jitter = random.randint(-2, 2)
                        paste_y = ly - char_h + jitter
                        pg.paste(ci, (cx, max(0, paste_y)), ci)
                        cx += ci.width + LETTER_SPACE
                    else:
                        # fallback: skip with fixed width
                        cx += int(char_h * 0.55) + LETTER_SPACE
                if wi < len(lwords) - 1:
                    cx += WORD_SPACE   # space between words

            # Underline if heading
            if is_heading:
                draw = ImageDraw.Draw(pg)
                draw.line([(MARGIN_LEFT, ly + 4), (cx, ly + 4)],
                           fill=ink, width=1)

            return pg, pgs, ly + LINE_SPACING

        for word in words:
            ww = word_width(word)
            if line_px + ww > CONTENT_W and line_words:
                page, pages, cur_y = flush_line(line_words, cur_y, page, pages)
                line_words = [word]
                line_px = ww + WORD_SPACE
            else:
                line_words.append(word)
                line_px += ww + WORD_SPACE

        if line_words:
            page, pages, cur_y = flush_line(line_words, cur_y, page, pages)

        return page, pages, cur_y

    # ------------------------------------------------------------------ #
    #  Public: generate PDF                                                #
    # ------------------------------------------------------------------ #

    def generate(self, output_path: str, student_name: str,
                  subject: str, exam_title: str,
                  qa_pairs: List[Dict]):

        pages: List[Image.Image] = []
        page = self._new_page()
        self._draw_header(page, student_name, subject, exam_title)
        cur_y = MARGIN_TOP + LINE_SPACING * 2 + 20   # start below header

        for i, qa in enumerate(qa_pairs):
            q_num    = qa.get("number", i + 1)
            question = qa.get("question", "")
            answer   = qa.get("answer", "")

            # ── Question heading ──────────────────────────────────────
            q_label = f"Q{q_num}. {question}" if question else f"Q{q_num}."
            page, pages, cur_y = self._render_text(
                pages, page, cur_y, q_label, is_heading=True)
            cur_y += 6   # small gap after heading

            # ── Answer ───────────────────────────────────────────────
            ans_text = "Ans. " + answer
            for para in ans_text.split("\n"):
                para = para.strip()
                if not para:
                    cur_y += LINE_SPACING // 2
                    continue
                page, pages, cur_y = self._render_text(
                    pages, page, cur_y, para)

            cur_y += LINE_SPACING   # gap between answers

        pages.append(page)
        self._save_pdf(pages, output_path)

    def _save_pdf(self, pages: List[Image.Image], output_path: str):
        rgb = [p.convert("RGB") for p in pages]
        rgb[0].save(output_path, "PDF", resolution=DPI,
                    save_all=True, append_images=rgb[1:])
        print(f"PDF saved: {output_path}  ({len(pages)} pages)")
