from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import os, uuid, base64, json
from pathlib import Path
from typing import List

from services.handwriting_analyzer import HandwritingAnalyzer
from services.pdf_generator import PDFGenerator
from services.openai_service import OpenAIService
from services.letter_extractor import char_library
from services.stitch_pdf_generator import StitchPDFGenerator

app = FastAPI(title="HandScript AI", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

UPLOAD_DIR = Path("uploads"); UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR = Path("outputs"); OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

handwriting_analyzer = HandwritingAnalyzer()
pdf_generator = PDFGenerator()
openai_service = OpenAIService()
profiles = {}


@app.get("/")
def root():
    return {"message": "HandScript AI v2 Running"}


# ─── STEP 1: Upload samples + analyze + extract characters ───────────────────

@app.post("/api/upload-samples")
async def upload_handwriting_samples(
    files: List[UploadFile] = File(...),
    student_name: str = Form(...)
):
    if len(files) < 2:
        raise HTTPException(400, "Please upload at least 2 handwriting samples")

    session_id = str(uuid.uuid4())
    session_dir = UPLOAD_DIR / session_id
    session_dir.mkdir(parents=True, exist_ok=True)

    saved_files = []
    base64_images = []

    for file in files:
        if not file.content_type.startswith("image/"):
            raise HTTPException(400, f"{file.filename} is not an image")
        file_path = session_dir / file.filename
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        saved_files.append(str(file_path))
        b64 = base64.b64encode(content).decode("utf-8")
        base64_images.append({
            "type": "image_url",
            "image_url": {"url": f"data:{file.content_type};base64,{b64}"}
        })

    # 1. Analyze style with GPT-4 Vision
    style_profile = await openai_service.analyze_handwriting_style(
        base64_images, student_name
    )

    # 2. Extract character regions from images
    print("Extracting character regions...")
    regions = char_library.save_crops_for_labeling(session_id, saved_files)

    # 3. Auto-label with GPT-4 Vision OCR (send only first 100 regions to save cost)
    ocr_batch = regions[:60]  # 60 regions × batch_size=5 = 12 API calls
    print(f"Auto-labeling {len(ocr_batch)} character regions with GPT-4 Vision...")
    labels = await openai_service.ocr_label_characters(ocr_batch)

    # 4. Apply labels to build character library
    char_library.apply_labels(session_id, labels)

    profiles[session_id] = {
        "student_name": student_name,
        "sample_files": saved_files,
        "style_profile": style_profile,
        "session_id": session_id,
        "char_count": len(labels),
        "regions_total": len(regions)
    }

    return {
        "session_id": session_id,
        "message": "Handwriting analyzed and character library built!",
        "style_profile": style_profile,
        "chars_extracted": len(labels),
        "regions_found": len(regions)
    }


# ─── STEP 2: Generate answer sheet ───────────────────────────────────────────

@app.post("/api/generate-answer-sheet")
async def generate_answer_sheet(
    session_id: str = Form(...),
    subject: str = Form(...),
    exam_title: str = Form(...),
    answers: str = Form(...),
):
    if session_id not in profiles:
        raise HTTPException(404, "Session not found. Please upload samples first.")

    profile = profiles[session_id]
    qa_pairs = json.loads(answers)

    # Style answers with GPT-4o-mini
    styled_answers = await openai_service.style_answers(
        qa_pairs, profile["style_profile"], profile["student_name"]
    )

    output_filename = f"exam_{session_id[:8]}_{uuid.uuid4().hex[:6]}.pdf"
    output_path = OUTPUT_DIR / output_filename

    # Try stitch approach first (real handwriting)
    stitch_gen = StitchPDFGenerator(session_id)

    if stitch_gen.has_enough_chars():
        print("Using STITCH approach — real handwritten characters")
        stitch_gen.generate(
            output_path=str(output_path),
            student_name=profile["student_name"],
            subject=subject,
            exam_title=exam_title,
            qa_pairs=styled_answers
        )
    else:
        # Fallback to font-based if not enough chars extracted
        print(f"Only {len(stitch_gen.char_cache)} chars found, using font fallback")
        pdf_generator.generate_answer_sheet(
            output_path=str(output_path),
            student_name=profile["student_name"],
            subject=subject,
            exam_title=exam_title,
            qa_pairs=styled_answers,
            style_profile=profile["style_profile"]
        )

    return {
        "pdf_url": f"/api/download/{output_filename}",
        "filename": output_filename,
        "method": "stitch" if stitch_gen.has_enough_chars() else "font",
        "chars_used": len(stitch_gen.char_cache),
        "message": "Answer sheet generated!"
    }


# ─── DOWNLOAD ────────────────────────────────────────────────────────────────

@app.get("/api/download/{filename}")
async def download_pdf(filename: str):
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(404, "File not found")
    return FileResponse(str(file_path), media_type="application/pdf",
                        filename=filename)


@app.get("/api/profile/{session_id}")
def get_profile(session_id: str):
    if session_id not in profiles:
        raise HTTPException(404, "Session not found")
    p = profiles[session_id].copy()
    p.pop("sample_files", None)
    return p
