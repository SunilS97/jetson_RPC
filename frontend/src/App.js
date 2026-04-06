import React, { useState, useEffect } from 'react';
import './styles/App.css';
import Training from './components/Training';
import GameBoard from './components/GameBoard';

const VIEWS = { HOME: 'home', TRAIN: 'train', PLAY: 'play' };

export default function App() {
  const [view, setView] = useState(VIEWS.HOME);
  const [modelReady, setModelReady] = useState(false);
  const [samples, setSamples] = useState({ rock: 0, paper: 0, scissors: 0 });

  useEffect(() => {
    fetchStatus();
  }, []);

  async function fetchStatus() {
    try {
      const res = await fetch('/api/status');
      const data = await res.json();
      setModelReady(data.model_ready);
      setSamples(data.samples || { rock: 0, paper: 0, scissors: 0 });
    } catch {
      // backend not yet reachable – silently ignore
    }
  }

  return (
    <div className="app">
      <header className="app-header">
        <span className="logo">✊ Jetson RPC</span>
        <nav>
          <button
            className={`nav-btn ${view === VIEWS.HOME ? 'active' : ''}`}
            onClick={() => setView(VIEWS.HOME)}
          >
            🏠 Home
          </button>
          <button
            className={`nav-btn ${view === VIEWS.TRAIN ? 'active' : ''}`}
            onClick={() => { setView(VIEWS.TRAIN); fetchStatus(); }}
          >
            🎓 Train
          </button>
          <button
            className={`nav-btn ${view === VIEWS.PLAY ? 'active' : ''}`}
            onClick={() => { setView(VIEWS.PLAY); fetchStatus(); }}
            disabled={!modelReady}
            title={modelReady ? 'Play!' : 'Train the model first!'}
          >
            🎮 Play
          </button>
        </nav>
      </header>

      <main className="app-main">
        {view === VIEWS.HOME && (
          <HomeScreen
            modelReady={modelReady}
            samples={samples}
            onTrain={() => setView(VIEWS.TRAIN)}
            onPlay={() => setView(VIEWS.PLAY)}
          />
        )}
        {view === VIEWS.TRAIN && (
          <Training onStatusChange={() => fetchStatus()} />
        )}
        {view === VIEWS.PLAY && modelReady && (
          <GameBoard />
        )}
        {view === VIEWS.PLAY && !modelReady && (
          <div className="notice">
            <p>🚫 No model yet! Go to <strong>Train</strong> first.</p>
            <button className="btn-primary" onClick={() => setView(VIEWS.TRAIN)}>
              Go Train →
            </button>
          </div>
        )}
      </main>
    </div>
  );
}

function HomeScreen({ modelReady, samples, onTrain, onPlay }) {
  const totalSamples = Object.values(samples).reduce((a, b) => a + b, 0);
  return (
    <div className="home">
      <h1 className="home-title">Rock ✊ Paper ✋ Scissors ✌️</h1>
      <p className="home-subtitle">
        Train your own AI on the Jetson and then challenge it!
      </p>

      <div className="cards">
        <div className="card">
          <div className="card-icon">🎓</div>
          <h2>1. Train</h2>
          <p>
            Take photos of your hand showing ✊ Rock, ✋ Paper, and ✌️ Scissors.
            The Jetson will learn what each move looks like!
          </p>
          <div className="sample-counts">
            {['rock', 'paper', 'scissors'].map((label) => (
              <span key={label} className="sample-badge">
                {label === 'rock' ? '✊' : label === 'paper' ? '✋' : '✌️'}{' '}
                {samples[label] || 0}
              </span>
            ))}
          </div>
          <button className="btn-primary" onClick={onTrain}>
            Start Training →
          </button>
        </div>

        <div className={`card ${!modelReady ? 'card-disabled' : ''}`}>
          <div className="card-icon">🎮</div>
          <h2>2. Play</h2>
          <p>
            {modelReady
              ? 'Show your hand move to the camera and see if you can beat the AI!'
              : 'Train the model first, then come back here to play!'}
          </p>
          {modelReady && totalSamples > 0 && (
            <p className="model-ready-badge">✅ Model ready ({totalSamples} samples)</p>
          )}
          <button
            className="btn-primary"
            onClick={onPlay}
            disabled={!modelReady}
          >
            {modelReady ? 'Play Now →' : '🔒 Locked'}
          </button>
        </div>
      </div>
    </div>
  );
}
