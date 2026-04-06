import React, { useRef, useState, useEffect, useCallback } from 'react';
import Webcam from 'react-webcam';

const OUTCOME_EMOJI = { win: '🏆', lose: '😢', draw: '🤝' };
const OUTCOME_TEXT = { win: 'You Win!', lose: 'AI Wins!', draw: "It's a Draw!" };
const MOVE_EMOJI = { rock: '✊', paper: '✋', scissors: '✌️' };

const WS_URL =
  (window.location.protocol === 'https:' ? 'wss://' : 'ws://') +
  window.location.host.replace(':3000', ':8000') +
  '/ws/game';

export default function GameBoard() {
  const webcamRef = useRef(null);
  const wsRef = useRef(null);

  const [connected, setConnected] = useState(false);
  const [mode, setMode] = useState('button'); // 'button' | 'camera'
  const [result, setResult] = useState(null);
  const [countdown, setCountdown] = useState(null);
  const [score, setScore] = useState({ wins: 0, losses: 0, draws: 0 });
  const [error, setError] = useState(null);

  // Connect WebSocket
  useEffect(() => {
    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onerror = () => setError('WebSocket connection failed');
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.type === 'result') {
        setResult(msg);
        setScore((prev) => ({
          wins: prev.wins + (msg.outcome === 'win' ? 1 : 0),
          losses: prev.losses + (msg.outcome === 'lose' ? 1 : 0),
          draws: prev.draws + (msg.outcome === 'draw' ? 1 : 0),
        }));
      } else if (msg.type === 'error') {
        setError(msg.message);
      }
    };

    return () => ws.close();
  }, []);

  function sendMove(move) {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      setResult(null);
      setError(null);
      wsRef.current.send(JSON.stringify({ type: 'move', move }));
    }
  }

  const captureAndSend = useCallback(() => {
    if (!webcamRef.current) return;
    const imageSrc = webcamRef.current.getScreenshot();
    if (!imageSrc) return;
    const base64 = imageSrc.split(',')[1];
    setResult(null);
    setError(null);
    wsRef.current.send(JSON.stringify({ type: 'image', data: base64 }));
  }, []);

  function startCameraCountdown() {
    setCountdown(3);
    setResult(null);
    let c = 3;
    const interval = setInterval(() => {
      c -= 1;
      setCountdown(c);
      if (c === 0) {
        clearInterval(interval);
        setCountdown(null);
        captureAndSend();
      }
    }, 1000);
  }

  return (
    <div className="gameboard">
      <h2>🎮 Play Rock Paper Scissors!</h2>

      <div className="scoreboard">
        <span className="score-item wins">🏆 {score.wins}</span>
        <span className="score-item draws">🤝 {score.draws}</span>
        <span className="score-item losses">😢 {score.losses}</span>
      </div>

      {!connected && (
        <div className="warning-box">⚡ Connecting to server…</div>
      )}

      <div className="mode-toggle">
        <button
          className={`mode-btn ${mode === 'button' ? 'active' : ''}`}
          onClick={() => setMode('button')}
        >
          👆 Button Mode
        </button>
        <button
          className={`mode-btn ${mode === 'camera' ? 'active' : ''}`}
          onClick={() => setMode('camera')}
        >
          📷 Camera Mode
        </button>
      </div>

      {mode === 'button' && (
        <div className="move-buttons">
          {['rock', 'paper', 'scissors'].map((move) => (
            <button
              key={move}
              className="move-btn"
              onClick={() => sendMove(move)}
              disabled={!connected}
            >
              <span className="move-emoji">{MOVE_EMOJI[move]}</span>
              <span className="move-name">{move.toUpperCase()}</span>
            </button>
          ))}
        </div>
      )}

      {mode === 'camera' && (
        <div className="camera-play-container">
          <Webcam
            ref={webcamRef}
            screenshotFormat="image/jpeg"
            width={480}
            height={360}
            className="webcam"
            mirrored
          />
          {countdown !== null && (
            <div className="countdown">{countdown === 0 ? '📸' : countdown}</div>
          )}
          <button
            className="btn-primary"
            onClick={startCameraCountdown}
            disabled={!connected || countdown !== null}
          >
            {countdown !== null ? `Get ready… ${countdown}` : '🎯 Shoot!'}
          </button>
        </div>
      )}

      {error && <div className="error-box">⚠️ {error}</div>}

      {result && (
        <div className={`result-box outcome-${result.outcome}`}>
          <div className="result-outcome">
            {OUTCOME_EMOJI[result.outcome]} {OUTCOME_TEXT[result.outcome]}
          </div>
          <div className="result-moves">
            <div className="move-display">
              <span className="move-emoji-large">{MOVE_EMOJI[result.player]}</span>
              <span className="move-label">You</span>
            </div>
            <span className="vs-text">VS</span>
            <div className="move-display">
              <span className="move-emoji-large">{MOVE_EMOJI[result.ai]}</span>
              <span className="move-label">AI</span>
            </div>
          </div>
          {result.confidence !== null && result.confidence !== undefined && (
            <p className="confidence">
              Confidence: {(result.confidence * 100).toFixed(1)}%
            </p>
          )}
        </div>
      )}
    </div>
  );
}
