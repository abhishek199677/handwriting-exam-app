# ✍️ HandScript AI – Handwritten Exam Answer Sheet Generator

A full-stack web application for KLU BCA students to generate AI-powered handwritten-style 
exam answer sheets in PDF format.

## 🏗️ Project Structure

```
handwriting-exam-app/
├── backend/
│   ├── main.py                    # FastAPI app & API routes
│   ├── requirements.txt           # Python dependencies
│   ├── Dockerfile
│   ├── .env.example
│   └── services/
│       ├── openai_service.py      # GPT-4 Vision + GPT-4o-mini for analysis & styling
│       ├── handwriting_analyzer.py # OpenCV local analysis
│       └── pdf_generator.py       # ReportLab A4 PDF generation
├── frontend/
│   ├── src/
│   │   ├── App.js                 # Main app with step flow
│   │   ├── App.css                # Full stylesheet
│   │   └── components/
│   │       ├── UploadSamples.js   # Step 1: Upload handwriting images
│   │       ├── AnswerForm.js      # Step 2: Enter Q&A pairs
│   │       └── DownloadSheet.js   # Step 3: Download PDF
│   ├── public/index.html
│   ├── package.json
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml
└── README.md
```

## 🚀 How It Works

```
1. You upload 2-6 photos of your handwriting
         ↓
2. GPT-4 Vision analyzes: slant, size, pressure, style, ink color
         ↓
3. You enter your exam questions and typed answers
         ↓
4. GPT-4o-mini rewrites answers in your natural hand-writing flow
   (abbreviations, natural pauses, student-style phrasing)
         ↓
5. ReportLab generates an A4 PDF with ruled lines, margin,
   header, and handwriting-style font matching your profile
         ↓
6. Download and submit to KLU portal ✅
```

## ⚙️ Setup & Run

### Prerequisites
- Python 3.10+
- Node.js 18+
- OpenAI API Key (get from https://platform.openai.com)

### Option 1: Run Locally (Recommended for development)

**Backend:**
```bash
cd backend
pip install -r requirements.txt

# Create .env file
echo "OPENAI_API_KEY=your_key_here" > .env

# Run server
uvicorn main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm start
# Opens at http://localhost:3000
```

### Option 2: Docker (One command)
```bash
# Create .env file in root
echo "OPENAI_API_KEY=your_key_here" > .env

docker-compose up --build
# App at http://localhost:3000
```

## 💡 Getting Best Results

| Tip | Details |
|-----|---------|
| Samples | 2-6 photos of YOUR handwriting on white/ruled paper |
| Lighting | Bright, even — no shadows, no glare |
| Content | Write 5+ full sentences per sample image |
| Pen | Use your actual exam pen (blue/black ink) |
| Answers | Paste complete answers; AI will style them naturally |

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| AI Vision | GPT-4o (OpenAI) | Analyze handwriting from images |
| AI Text | GPT-4o-mini (OpenAI) | Style answers like a student |
| CV | OpenCV | Local image analysis |
| PDF | ReportLab | A4 page generation |
| Backend | FastAPI (Python) | REST API |
| Frontend | React 18 | Web UI |
| Fonts | Google Fonts (Caveat, Kalam, Handlee) | Handwriting rendering |

## 📁 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/upload-samples` | POST | Upload handwriting images + name |
| `/api/generate-answer-sheet` | POST | Generate PDF from Q&A pairs |
| `/api/download/{filename}` | GET | Download generated PDF |
| `/api/profile/{session_id}` | GET | Get analyzed style profile |

## 💰 OpenAI Cost Estimate
- Per session: ~$0.02–0.05 (GPT-4o Vision for samples + GPT-4o-mini for answers)
- Very affordable for exam use

## ⚠️ Notes
- Sessions are stored in memory; restart clears them (add Redis/DB for persistence)
- PDF font is downloaded once and cached in `/fonts` folder
- Max file upload: 6 images, each <10MB

<!-- uvicorn main:app --reload --port 8000 -->
