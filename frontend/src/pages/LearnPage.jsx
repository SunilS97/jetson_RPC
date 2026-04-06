import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import TrainingModal from '../components/TrainingModal';
import './LearnPage.css';

const versions = [
  {
    id: 1,
    name: 'Version 1',
    description: 'Friendly starter model for quick practice.',
    color: 'orange',
  },
  {
    id: 2,
    name: 'Version 2',
    description: 'Balanced model that adapts to your moves.',
    color: 'blue',
  },
  {
    id: 3,
    name: 'Version 3',
    description: 'Challenging model for bold players.',
    color: 'green',
  },
];

function LearnPage() {
  const [selectedVersion, setSelectedVersion] = useState(2);
  const [showTrainingModal, setShowTrainingModal] = useState(false);
  const navigate = useNavigate();

  return (
    <div className="learn-container">
      <div className="learn-content">
        <h1 className="learn-title">Choose the model to train and play</h1>
        <p className="learn-subtitle">
          Pick a version, then train it before you challenge Jetson.
        </p>

        <div className="version-cards">
          {versions.map((version) => (
            <div
              key={version.id}
              className={`version-card version-card-${version.color} ${
                selectedVersion === version.id ? 'selected' : ''
              }`}
              onClick={() => setSelectedVersion(version.id)}
            >
              <h3 className={`version-name version-name-${version.color}`}>
                {version.name}
              </h3>
              <p className="version-description">{version.description}</p>
            </div>
          ))}
        </div>

        <div className="learn-buttons">
          <button 
            className="btn btn-train"
            onClick={() => setShowTrainingModal(true)}
          >
            Train
          </button>
          <button className="btn btn-play" disabled>
            Play
          </button>
        </div>

        <button className="back-link" onClick={() => navigate('/')}>
          Back to Home
        </button>
      </div>

      {showTrainingModal && (
        <TrainingModal
          version={selectedVersion}
          onClose={() => setShowTrainingModal(false)}
        />
      )}
    </div>
  );
}

export default LearnPage;
