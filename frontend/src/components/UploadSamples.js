import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import axios from 'axios';
import toast from 'react-hot-toast';

export default function UploadSamples({ onSuccess }) {
  const [files, setFiles] = useState([]);
  const [studentName, setStudentName] = useState('');
  const [loading, setLoading] = useState(false);
  const [previews, setPreviews] = useState([]);

  const onDrop = useCallback((acceptedFiles) => {
    if (acceptedFiles.length + files.length > 6) {
      toast.error('Maximum 6 sample images allowed');
      return;
    }
    const newPreviews = acceptedFiles.map(f => URL.createObjectURL(f));
    setPreviews(prev => [...prev, ...newPreviews]);
    setFiles(prev => [...prev, ...acceptedFiles]);
  }, [files]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'image/*': ['.pdf', '.jpg', '.jpeg', '.png', '.webp'] },
    maxFiles: 6
  });

  const removeFile = (index) => {
    setFiles(prev => prev.filter((_, i) => i !== index));
    setPreviews(prev => prev.filter((_, i) => i !== index));
  };

  const handleSubmit = async () => {
    if (!studentName.trim()) {
      toast.error('Please enter your name');
      return;
    }
    if (files.length < 2) {
      toast.error('Please upload at least 2 handwriting samples');
      return;
    }

    setLoading(true);
    const formData = new FormData();
    formData.append('student_name', studentName);
    files.forEach(f => formData.append('files', f));

    try {
      const res = await axios.post('/api/upload-samples', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast.success('Handwriting analyzed! ✨');
      onSuccess(res.data.session_id, res.data.style_profile);
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Upload failed. Check your API key.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <h2 className="card-title">📸 Upload Your Handwriting Samples</h2>
      <p className="card-desc">
        Upload 2–6 images of your handwriting. Use A4 paper with clear writing. 
        The AI will analyze your style and replicate it in your exam answers.
      </p>

      <div className="field">
        <label className="label">Your Full Name</label>
        <input
          className="input"
          type="text"
          placeholder="e.g. Rahul Sharma"
          value={studentName}
          onChange={e => setStudentName(e.target.value)}
        />
      </div>

      <div {...getRootProps()} className={`dropzone ${isDragActive ? 'active' : ''}`}>
        <input {...getInputProps()} />
        <div className="dropzone-content">
          <span className="dropzone-icon">📂</span>
          <p>{isDragActive ? 'Drop images here...' : 'Drag & drop handwriting photos here'}</p>
          <p className="dropzone-sub">or click to browse — JPG, PNG, WEBP (min 2, max 6)</p>
        </div>
      </div>

      {previews.length > 0 && (
        <div className="preview-grid">
          {previews.map((src, i) => (
            <div key={i} className="preview-item">
              <img src={src} alt={`sample ${i+1}`} className="preview-img" />
              <button className="remove-btn" onClick={() => removeFile(i)}>✕</button>
              <div className="preview-label">Sample {i + 1}</div>
            </div>
          ))}
        </div>
      )}

      <div className="tip-box">
        <strong>💡 Tips for best results:</strong>
        <ul>
          <li>Write on plain white or ruled paper</li>
          <li>Write at least 3–5 full sentences per sample</li>
          <li>Use your actual exam pen (blue/black)</li>
          <li>Take photo in good lighting, no shadows</li>
          <li>Upload samples from different days for variety</li>
        </ul>
      </div>

      <button
        className="btn-primary"
        onClick={handleSubmit}
        disabled={loading || files.length < 2 || !studentName.trim()}
      >
        {loading ? (
          <span>🔄 Analyzing handwriting with AI...</span>
        ) : (
          <span>Analyze My Handwriting →</span>
        )}
      </button>
    </div>
  );
}
