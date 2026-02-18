import React, { useState } from 'react';
import axios from 'axios';
import toast from 'react-hot-toast';

const SUBJECTS = [
  'Data Structures', 'DBMS', 'Operating Systems', 'Computer Networks',
  'OOP with Java', 'Python Programming', 'Web Technologies',
  'Software Engineering', 'Computer Organization', 'Mathematics'
];

export default function AnswerForm({ sessionId, styleProfile, onSuccess }) {
  const [subject, setSubject] = useState('');
  const [examTitle, setExamTitle] = useState('');
  const [questions, setQuestions] = useState([
    { number: 1, question: '', answer: '' }
  ]);
  const [loading, setLoading] = useState(false);

  const addQuestion = () => {
    if (questions.length >= 10) {
      toast.error('Maximum 10 questions per sheet');
      return;
    }
    setQuestions([...questions, { number: questions.length + 1, question: '', answer: '' }]);
  };

  const removeQuestion = (index) => {
    if (questions.length === 1) return;
    const updated = questions.filter((_, i) => i !== index).map((q, i) => ({ ...q, number: i + 1 }));
    setQuestions(updated);
  };

  const updateQuestion = (index, field, value) => {
    const updated = [...questions];
    updated[index][field] = value;
    setQuestions(updated);
  };

  const handleSubmit = async () => {
    if (!subject.trim() || !examTitle.trim()) {
      toast.error('Please fill subject and exam title');
      return;
    }
    const validQs = questions.filter(q => q.answer.trim());
    if (validQs.length === 0) {
      toast.error('Please enter at least one answer');
      return;
    }

    setLoading(true);
    const formData = new FormData();
    formData.append('session_id', sessionId);
    formData.append('subject', subject);
    formData.append('exam_title', examTitle);
    formData.append('answers', JSON.stringify(validQs));

    try {
      const res = await axios.post('/api/generate-answer-sheet', formData);
      toast.success('Answer sheet generated! 🎉');
      onSuccess(res.data.pdf_url, res.data.filename);
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Generation failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card wide">
      <h2 className="card-title">📝 Enter Your Exam Answers</h2>

      {styleProfile && (
        <div className="style-badge-row">
          <span className="style-badge">✍️ Style: {styleProfile.letter_style}</span>
          <span className="style-badge">📐 Slant: {styleProfile.slant}</span>
          <span className="style-badge">📏 Size: {styleProfile.size}</span>
          <span className="style-badge">🖊️ Ink: {styleProfile.ink_color}</span>
        </div>
      )}

      <div className="field-row">
        <div className="field">
          <label className="label">Subject</label>
          <select className="input" value={subject} onChange={e => setSubject(e.target.value)}>
            <option value="">-- Select Subject --</option>
            {SUBJECTS.map(s => <option key={s} value={s}>{s}</option>)}
            <option value="other">Other</option>
          </select>
        </div>
        <div className="field">
          <label className="label">Exam Title</label>
          <input
            className="input"
            type="text"
            placeholder="e.g. Mid Semester Exam – Feb 2026"
            value={examTitle}
            onChange={e => setExamTitle(e.target.value)}
          />
        </div>
      </div>

      <div className="questions-section">
        {questions.map((q, i) => (
          <div key={i} className="question-block">
            <div className="question-header">
              <span className="q-number">Q{q.number}</span>
              {questions.length > 1 && (
                <button className="remove-q-btn" onClick={() => removeQuestion(i)}>✕ Remove</button>
              )}
            </div>

            <div className="field">
              <label className="label">Question (optional)</label>
              <input
                className="input"
                type="text"
                placeholder="e.g. What is a linked list? Define with example."
                value={q.question}
                onChange={e => updateQuestion(i, 'question', e.target.value)}
              />
            </div>

            <div className="field">
              <label className="label">Your Answer *</label>
              <textarea
                className="textarea"
                rows={6}
                placeholder="Type or paste your full answer here. The AI will rewrite it in your handwriting style..."
                value={q.answer}
                onChange={e => updateQuestion(i, 'answer', e.target.value)}
              />
              <span className="char-count">{q.answer.length} characters</span>
            </div>
          </div>
        ))}
      </div>

      <div className="btn-row">
        <button className="btn-secondary" onClick={addQuestion}>
          + Add Another Question
        </button>
        <button
          className="btn-primary"
          onClick={handleSubmit}
          disabled={loading}
        >
          {loading ? '🔄 Generating PDF (1-2 min)...' : '📄 Generate Handwritten PDF →'}
        </button>
      </div>

      <div className="info-box">
        <strong>ℹ️ What happens next:</strong> The AI adapts your answers to match your handwriting style 
        (natural abbreviations, flow, breaks), then generates a PDF on A4 ruled paper 
        with realistic handwriting. Download and submit to your KLU portal.
      </div>
    </div>
  );
}
