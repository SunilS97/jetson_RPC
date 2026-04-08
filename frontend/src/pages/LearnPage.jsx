import { useState, useEffect } from 'react';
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
  const [trainedVersions, setTrainedVersions] = useState({});
  const navigate = useNavigate();

  // Check which versions have trained models on mount
  useEffect(() => {
    const checkTrainedVersions = async () => {
      const trained = {};
      for (const v of [1, 2, 3]) {
        try {
          const response = await fetch(`http://localhost:8000/api/training/status/V${v}`);
          const data = await response.json();
          trained[v] = data.has_trained_model;
        } catch {
          trained[v] = false;
        }
      }
      setTrainedVersions(trained);
    };
    checkTrainedVersions();
  }, []);

  const handleTrainingComplete = (version, data) => {
    console.log(`Training complete for V${version}:`, data);
    setTrainedVersions(prev => ({ ...prev, [version]: true }));
    // Navigate to home after successful training
    navigate('/');
  };

  const isSelectedVersionTrained = trainedVersions[selectedVersion] === true;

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
          <button 
            className={`btn btn-play ${isSelectedVersionTrained ? 'enabled' : ''}`}
            disabled={!isSelectedVersionTrained}
          >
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
          onTrainingComplete={handleTrainingComplete}
        />
      )}
    </div>
  );
}

export default LearnPage;
