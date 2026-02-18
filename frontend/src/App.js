import React, { useState } from 'react';
import { Toaster } from 'react-hot-toast';
import UploadSamples from './components/UploadSamples';
import AnswerForm from './components/AnswerForm';
import DownloadSheet from './components/DownloadSheet';
import './App.css';

const STEPS = ['Upload Handwriting', 'Enter Answers', 'Download PDF'];

export default function App() {
  const [step, setStep] = useState(0);
  const [sessionId, setSessionId] = useState(null);
  const [styleProfile, setStyleProfile] = useState(null);
  const [downloadUrl, setDownloadUrl] = useState(null);
  const [filename, setFilename] = useState(null);

  const handleSamplesUploaded = (sid, profile) => {
    setSessionId(sid);
    setStyleProfile(profile);
    setStep(1);
  };

  const handlePdfGenerated = (url, fname) => {
    setDownloadUrl(url);
    setFilename(fname);
    setStep(2);
  };

  return (
    <div className="app">
      <Toaster position="top-right" />
      
      {/* Header */}
      <header className="header">
        <div className="header-content">
          <h1 className="logo">✍️ HandScript AI</h1>
          <p className="tagline">Generate your handwritten answer sheets powered by AI</p>
        </div>
      </header>

      {/* Step indicator */}
      <div className="steps-bar">
        {STEPS.map((s, i) => (
          <div key={i} className={`step ${i === step ? 'active' : ''} ${i < step ? 'done' : ''}`}>
            <div className="step-circle">{i < step ? '✓' : i + 1}</div>
            <span className="step-label">{s}</span>
            {i < STEPS.length - 1 && <div className="step-line" />}
          </div>
        ))}
      </div>

      {/* Main content */}
      <main className="main">
        {step === 0 && (
          <UploadSamples onSuccess={handleSamplesUploaded} />
        )}
        {step === 1 && (
          <AnswerForm 
            sessionId={sessionId} 
            styleProfile={styleProfile}
            onSuccess={handlePdfGenerated} 
          />
        )}
        {step === 2 && (
          <DownloadSheet 
            downloadUrl={downloadUrl} 
            filename={filename}
            onReset={() => { setStep(0); setSessionId(null); setDownloadUrl(null); }}
          />
        )}
      </main>

      <footer className="footer">
        <p>Built for KLU BCA Students | AI-Powered Handwriting Synthesis</p>
      </footer>
    </div>
  );
}
