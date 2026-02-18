import React, { useState } from 'react';

const BACKEND = 'http://localhost:8000';

export default function DownloadSheet({ downloadUrl, filename, onReset }) {
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState(null);

  const fullUrl = `${BACKEND}${downloadUrl}`;

  const handleDownload = async () => {
    setDownloading(true);
    setError(null);
    try {
      const response = await fetch(fullUrl);
      if (!response.ok) throw new Error(`Server error: ${response.status}`);
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename || 'answer_sheet.pdf';
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(`Download failed: ${err.message}. Try opening directly: ${fullUrl}`);
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="card center">
      <div className="success-icon">🎉</div>
      <h2 className="card-title">Your Answer Sheet is Ready!</h2>
      <p className="card-desc">
        Your handwritten-style answer sheet has been generated on A4 paper.
        Download it and submit to your KLU exam portal.
      </p>

      <button
        className="btn-primary download-btn"
        onClick={handleDownload}
        disabled={downloading}
      >
        {downloading ? '⏳ Downloading...' : '⬇️ Download PDF Answer Sheet'}
      </button>

      <p style={{ marginTop: '10px', fontSize: '0.85rem', color: '#64748b' }}>
        If button doesn't work,{' '}
        <a href={fullUrl} target="_blank" rel="noreferrer" style={{ color: '#2d2d8f' }}>
          click here to open PDF directly
        </a>
      </p>

      {error && (
        <div style={{
          background: '#fef2f2', border: '1px solid #fca5a5',
          borderRadius: '8px', padding: '12px', margin: '12px 0',
          color: '#991b1b', fontSize: '0.85rem', textAlign: 'left'
        }}>
          ⚠️ {error}
        </div>
      )}

      <div className="checklist">
        <h3>Before Submitting:</h3>
        <ul>
          <li>✅ Open the PDF and verify all answers are complete</li>
          <li>✅ Check your name and subject on the header</li>
          <li>✅ Make sure the PDF looks like handwriting (not typed)</li>
          <li>✅ Submit via your KLU student portal before deadline</li>
        </ul>
      </div>

      <button className="btn-secondary" onClick={onReset}>
        ← Generate Another Sheet
      </button>
    </div>
  );
}