import React, { useRef, useState } from 'react';
import Webcam from 'react-webcam';

const LABELS = [
  { key: 'rock', emoji: '✊', name: 'Rock' },
  { key: 'paper', emoji: '✋', name: 'Paper' },
  { key: 'scissors', emoji: '✌️', name: 'Scissors' },
];

export default function Training({ onStatusChange }) {
  const webcamRef = useRef(null);
  const [selectedLabel, setSelectedLabel] = useState('rock');
  const [counts, setCounts] = useState({ rock: 0, paper: 0, scissors: 0 });
  const [capturing, setCapturing] = useState(false);
  const [training, setTraining] = useState(false);
  const [trainResult, setTrainResult] = useState(null);
  const [error, setError] = useState(null);

  async function captureImage() {
    if (!webcamRef.current) return;
    const imageSrc = webcamRef.current.getScreenshot();
    if (!imageSrc) return;

    setCapturing(true);
    setError(null);
    try {
      // Convert base64 data URL to Blob
      const blob = await (await fetch(imageSrc)).blob();
      const formData = new FormData();
      formData.append('label', selectedLabel);
      formData.append('file', blob, 'capture.jpg');

      const res = await fetch('/api/collect', { method: 'POST', body: formData });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setCounts(data.counts);
      onStatusChange && onStatusChange();
    } catch (err) {
      setError(err.message);
    } finally {
      setCapturing(false);
    }
  }

  async function startTraining() {
    setTraining(true);
    setTrainResult(null);
    setError(null);
    try {
      const res = await fetch('/api/train', { method: 'POST' });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || JSON.stringify(data));
      setTrainResult(data);
      onStatusChange && onStatusChange();
    } catch (err) {
      setError(err.message);
    } finally {
      setTraining(false);
    }
  }

  const totalSamples = Object.values(counts).reduce((a, b) => a + b, 0);
  const canTrain = LABELS.every((l) => counts[l.key] >= 1);

  return (
    <div className="training">
      <h2>🎓 Train Your AI</h2>
      <p className="training-intro">
        Take at least <strong>20 photos</strong> of each gesture so the AI can learn!
      </p>

      <div className="label-selector">
        {LABELS.map((l) => (
          <button
            key={l.key}
            className={`label-btn ${selectedLabel === l.key ? 'selected' : ''}`}
            onClick={() => setSelectedLabel(l.key)}
          >
            {l.emoji} {l.name}
            <span className="count-badge">{counts[l.key]}</span>
          </button>
        ))}
      </div>

      <div className="camera-container">
        <Webcam
          ref={webcamRef}
          screenshotFormat="image/jpeg"
          width={480}
          height={360}
          className="webcam"
          mirrored
        />
        <button
          className="btn-capture"
          onClick={captureImage}
          disabled={capturing}
        >
          {capturing ? '📸 Saving…' : `📸 Capture as ${selectedLabel.toUpperCase()}`}
        </button>
      </div>

      <div className="sample-summary">
        {LABELS.map((l) => (
          <div key={l.key} className={`summary-row ${counts[l.key] >= 20 ? 'complete' : ''}`}>
            <span>{l.emoji} {l.name}</span>
            <div className="progress-bar">
              <div
                className="progress-fill"
                style={{ width: `${Math.min((counts[l.key] / 20) * 100, 100)}%` }}
              />
            </div>
            <span>{counts[l.key]} / 20</span>
          </div>
        ))}
        <p className="total-samples">Total collected: {totalSamples}</p>
      </div>

      {error && <div className="error-box">⚠️ {error}</div>}

      {trainResult && (
        <div className="success-box">
          ✅ Training complete! Accuracy:{' '}
          <strong>{(trainResult.val_accuracy * 100).toFixed(1)}%</strong>
        </div>
      )}

      <button
        className="btn-train"
        onClick={startTraining}
        disabled={training || !canTrain}
        title={canTrain ? 'Train the model' : 'Need at least 1 image per class'}
      >
        {training ? '⏳ Training… (this may take a minute)' : '🚀 Train Model'}
      </button>
    </div>
  );
}
