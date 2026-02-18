from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm, cm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import getSampleStyleSheet
import os
import random
import math
from pathlib import Path
from typing import List, Dict, Any, Optional
import requests

# Handwriting-style Google Fonts to download
HANDWRITING_FONTS = {
    "cursive": {
        "name": "Caveat",
        "url": "https://github.com/google/fonts/raw/main/ofl/caveat/Caveat-Regular.ttf",
        "bold_url": "https://github.com/google/fonts/raw/main/ofl/caveat/Caveat-Bold.ttf"
    },
    "print": {
        "name": "Architects Daughter",
        "url": "https://github.com/google/fonts/raw/main/ofl/architectsdaughter/ArchitectsDaughter-Regular.ttf",
    },
    "mixed": {
        "name": "Handlee",
        "url": "https://github.com/google/fonts/raw/main/ofl/handlee/Handlee-Regular.ttf",
    },
    "default": {
        "name": "Kalam",
        "url": "https://github.com/google/fonts/raw/main/ofl/kalam/Kalam-Regular.ttf",
        "bold_url": "https://github.com/google/fonts/raw/main/ofl/kalam/Kalam-Bold.ttf"
    }
}

FONT_CACHE_DIR = Path("fonts")
FONT_CACHE_DIR.mkdir(exist_ok=True)


def download_font(url: str, font_name: str) -> Optional[str]:
    """Download a font file if not already cached"""
    font_path = FONT_CACHE_DIR / f"{font_name}.ttf"
    if font_path.exists():
        return str(font_path)
    try:
        print(f"Downloading font: {font_name}")
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        with open(font_path, "wb") as f:
            f.write(response.content)
        return str(font_path)
    except Exception as e:
        print(f"Font download failed for {font_name}: {e}")
        return None


def register_fonts(style_profile: Dict) -> tuple[str, str]:
    """Register appropriate handwriting font based on style"""
    letter_style = style_profile.get("letter_style", "default")
    font_info = HANDWRITING_FONTS.get(letter_style, HANDWRITING_FONTS["default"])
    font_name = font_info["name"].replace(" ", "")
    
    # Try to download and register
    font_path = download_font(font_info["url"], font_name)
    if font_path:
        try:
            pdfmetrics.registerFont(TTFont(font_name, font_path))
        except Exception:
            return "Helvetica", "Helvetica-Bold"
    else:
        return "Helvetica", "Helvetica-Bold"

    bold_name = font_name + "Bold"
    bold_url = font_info.get("bold_url")
    if bold_url:
        bold_path = download_font(bold_url, bold_name)
        if bold_path:
            try:
                pdfmetrics.registerFont(TTFont(bold_name, bold_path))
            except Exception:
                bold_name = font_name
    else:
        bold_name = font_name

    return font_name, bold_name


class PDFGenerator:

    def generate_answer_sheet(
        self,
        output_path: str,
        student_name: str,
        subject: str,
        exam_title: str,
        qa_pairs: List[Dict],
        style_profile: Dict
    ):
        # Style parameters
        slant = style_profile.get("slant", "upright")
        size_cat = style_profile.get("size", "medium")
        ink_color = style_profile.get("ink_color", "blue")
        baseline = style_profile.get("baseline", "slightly wavy")
        irregularity = style_profile.get("letter_irregularity", "medium")

        # Font size based on writing size
        font_size = {"small": 12, "medium": 15, "large": 18}.get(size_cat, 15)
        line_height = font_size * 1.9

        # Ink color
        if "blue" in ink_color.lower():
            ink = colors.HexColor("#1a3a8f")  # realistic blue ink
        else:
            ink = colors.HexColor("#0a0a0a")  # near-black

        # Page setup
        page_width, page_height = A4
        margin_left = 25 * mm
        margin_right = 15 * mm
        margin_top = 20 * mm
        margin_bottom = 20 * mm
        content_width = page_width - margin_left - margin_right
        
        # Register fonts
        main_font, bold_font = register_fonts(style_profile)

        c = canvas.Canvas(output_path, pagesize=A4)
        
        # Jitter settings based on irregularity
        jitter_map = {"low": 0.5, "medium": 1.2, "high": 2.5}
        jitter = jitter_map.get(irregularity, 1.2)
        
        # Slant transform
        slant_map = {"right": -0.1, "left": 0.1, "upright": 0.0}
        slant_val = slant_map.get(slant, 0.0)

        def new_page(page_num):
            """Draw ruled lines and margin line like real exam paper"""
            # Light ruled lines
            c.setStrokeColor(colors.HexColor("#c8d8f0"))
            c.setLineWidth(0.4)
            y = page_height - margin_top - line_height
            while y > margin_bottom:
                c.line(margin_left - 5*mm, y, page_width - margin_right, y)
                y -= line_height

            # Red margin line
            c.setStrokeColor(colors.HexColor("#f08080"))
            c.setLineWidth(0.8)
            c.line(margin_left - 2*mm, page_height - margin_top,
                   margin_left - 2*mm, margin_bottom)

            # Page number
            c.setFont(main_font, 9)
            c.setFillColor(colors.HexColor("#888888"))
            c.drawCentredString(page_width / 2, 10 * mm, str(page_num))

        def draw_text_handwritten(text: str, x: float, y: float, 
                                   font_size: float, bold: bool = False,
                                   max_width: float = None) -> float:
            """Draw text with subtle handwriting characteristics. Returns new Y position."""
            font = bold_font if bold else main_font
            if max_width is None:
                max_width = content_width

            c.setFont(font, font_size)
            c.setFillColor(ink)

            # Word-wrap
            words = text.split()
            lines_to_draw = []
            current_line = []
            current_width = 0

            for word in words:
                word_width = c.stringWidth(word + " ", font, font_size)
                if current_width + word_width > max_width and current_line:
                    lines_to_draw.append(" ".join(current_line))
                    current_line = [word]
                    current_width = word_width
                else:
                    current_line.append(word)
                    current_width += word_width

            if current_line:
                lines_to_draw.append(" ".join(current_line))

            current_y = y
            for line_text in lines_to_draw:
                if current_y < margin_bottom + line_height:
                    c.showPage()
                    nonlocal page_num
                    page_num += 1
                    new_page(page_num)
                    current_y = page_height - margin_top - line_height
                    c.setFont(font, font_size)
                    c.setFillColor(ink)

                # Add subtle baseline wobble
                wobble = random.uniform(-jitter * 0.3, jitter * 0.3) if baseline != "straight" else 0
                
                # Apply slight slant via text matrix
                c.saveState()
                c.transform(1, 0, slant_val, 1, 0, 0)
                
                draw_x = x + slant_val * current_y * (-1)  # compensate for transform
                c.drawString(x, current_y + wobble, line_text)
                c.restoreState()
                
                current_y -= line_height

            return current_y

        # === HEADER PAGE ===
        page_num = 1
        new_page(page_num)
        
        # University / exam header box
        c.setStrokeColor(colors.HexColor("#333333"))
        c.setFillColor(colors.white)
        c.setLineWidth(1)
        c.rect(margin_left - 2*mm, page_height - 60*mm, 
               content_width + 4*mm, 50*mm, stroke=1, fill=1)

        # Header text (printed style - simulate pre-printed form)
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(colors.black)
        c.drawCentredString(page_width/2, page_height - 20*mm, 
                           "KL UNIVERSITY - ONLINE EXAMINATION")
        c.setFont("Helvetica", 10)
        c.drawCentredString(page_width/2, page_height - 28*mm, exam_title)
        
        # Form fields
        c.setFont("Helvetica", 9)
        fields_y = page_height - 38*mm
        c.drawString(margin_left, fields_y, "Subject:")
        c.drawString(margin_left, fields_y - 8*mm, "Student Name:")
        c.drawString(page_width/2 + 5*mm, fields_y, "Semester:")
        c.drawString(page_width/2 + 5*mm, fields_y - 8*mm, "Date:")

        # Handwritten fill-in values
        c.setFont(main_font, 13)
        c.setFillColor(ink)
        c.drawString(margin_left + 22*mm, fields_y, subject)
        c.drawString(margin_left + 32*mm, fields_y - 8*mm, student_name)
        c.drawString(page_width/2 + 30*mm, fields_y, "2nd Sem")
        
        from datetime import date
        c.drawString(page_width/2 + 22*mm, fields_y - 8*mm, date.today().strftime("%d/%m/%Y"))

        # Start answers
        current_y = page_height - 65*mm

        for i, qa in enumerate(qa_pairs):
            if current_y < margin_bottom + line_height * 3:
                c.showPage()
                page_num += 1
                new_page(page_num)
                current_y = page_height - margin_top - line_height

            q_num = qa.get("number", i + 1)
            question = qa.get("question", "")
            answer = qa.get("answer", "")

            # Question number + question (slightly bolder)
            q_label = f"Q{q_num}. {question}" if question else f"Q{q_num}."
            
            # Underline question
            c.saveState()
            c.setFont(bold_font if bold_font != main_font else main_font, font_size + 1)
            c.setFillColor(ink)
            label_width = c.stringWidth(q_label, bold_font if bold_font != main_font else main_font, font_size + 1)
            
            wobble = random.uniform(-jitter * 0.3, jitter * 0.3)
            c.drawString(margin_left, current_y + wobble, q_label)
            
            # Underline question
            c.setStrokeColor(ink)
            c.setLineWidth(0.5)
            c.line(margin_left, current_y - 1, 
                   min(margin_left + label_width, page_width - margin_right), current_y - 1)
            c.restoreState()
            
            current_y -= line_height * 1.3

            # Answer - handle multi-paragraph
            if "Ans:" not in answer and "Answer:" not in answer:
                answer_text = "Ans. " + answer
            else:
                answer_text = answer

            # Split into paragraphs
            paragraphs = answer_text.split('\n')
            for para in paragraphs:
                para = para.strip()
                if not para:
                    current_y -= line_height * 0.5
                    continue
                current_y = draw_text_handwritten(
                    para, margin_left, current_y, font_size
                )
                current_y -= line_height * 0.3  # paragraph spacing

            # Space between answers
            current_y -= line_height * 1.5

        c.save()
        print(f"PDF saved to {output_path}")
