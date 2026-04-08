import { useState, useRef, useEffect } from 'react';
import './TrainingModal.css';

const gestures = [
  { id: 'scissors', name: 'Scissors', color: 'orange' },
  { id: 'rock', name: 'Rock', color: 'blue' },
  { id: 'paper', name: 'Paper', color: 'green' },
];

const MAX_IMAGES = 2;

function TrainingModal({ version, onClose, onTrainingComplete }) {
  const [selectedGesture, setSelectedGesture] = useState(null);
  const [gestureCounts, setGestureCounts] = useState({
    scissors: 0,
    rock: 0,
    paper: 0,
  });
  const [cameraEnabled, setCameraEnabled] = useState(false);
  const [cameras, setCameras] = useState([]);
  const [selectedCamera, setSelectedCamera] = useState('');
  const [capturedImage, setCapturedImage] = useState(null);
  const [showNamePopup, setShowNamePopup] = useState(false);
  const [imageName, setImageName] = useState('');
  const [showCompletionPopup, setShowCompletionPopup] = useState(false);
  const [isTraining, setIsTraining] = useState(false);
  const [trainingError, setTrainingError] = useState(null);
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const canvasRef = useRef(null);

  const totalCount = gestureCounts.scissors + gestureCounts.rock + gestureCounts.paper;
  const totalMax = MAX_IMAGES * 3;

  // Get available cameras
  useEffect(() => {
    async function getCameras() {
      try {
        // Request permission first
        await navigator.mediaDevices.getUserMedia({ video: true });
        const devices = await navigator.mediaDevices.enumerateDevices();
        const videoDevices = devices.filter(device => device.kind === 'videoinput');
        setCameras(videoDevices);
        if (videoDevices.length > 0) {
          setSelectedCamera(videoDevices[0].deviceId);
        }
      } catch (err) {
        console.error('Error getting cameras:', err);
      }
    }
    getCameras();

    return () => {
      // Cleanup stream on unmount
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
      }
    };
  }, []);

  const enableCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { deviceId: selectedCamera ? { exact: selectedCamera } : undefined }
      });
      streamRef.current = stream;
      setCameraEnabled(true);
    } catch (err) {
      console.error('Error enabling camera:', err);
      alert('Could not access camera. Please check permissions.');
    }
  };

  // Set video stream when camera is enabled
  useEffect(() => {
    if (cameraEnabled && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
      videoRef.current.play().catch(err => console.error('Error playing video:', err));
    }
  }, [cameraEnabled]);

  const handleCameraChange = async (deviceId) => {
    setSelectedCamera(deviceId);
    if (cameraEnabled && streamRef.current) {
      // Stop current stream
      streamRef.current.getTracks().forEach(track => track.stop());
      // Start new stream with selected camera
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { deviceId: { exact: deviceId } }
        });
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.play().catch(err => console.error('Error playing video:', err));
        }
      } catch (err) {
        console.error('Error switching camera:', err);
      }
    }
  };

  const handleCapture = () => {
    if (!selectedGesture) {
      alert('Please select a gesture first!');
      return;
    }
    if (gestureCounts[selectedGesture] >= MAX_IMAGES) {
      alert(`You've already captured ${MAX_IMAGES} images for ${selectedGesture}!`);
      return;
    }
    if (!videoRef.current) return;

    // Capture frame from video
    const video = videoRef.current;
    const canvas = canvasRef.current;
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0);
    
    // Convert to data URL
    const imageData = canvas.toDataURL('image/jpeg', 0.9);
    setCapturedImage(imageData);
    
    // Clear gesture input - user will type the gesture
    setImageName('');
    
    // Show naming popup
    setShowNamePopup(true);
  };

  const handleSaveImage = async () => {
    const gesture = imageName.trim().toLowerCase();
    
    // Validate gesture
    const validGestures = ['rock', 'paper', 'scissors'];
    if (!gesture) {
      alert('Please enter a gesture name (rock, paper, or scissors)');
      return;
    }
    if (!validGestures.includes(gesture)) {
      alert('Invalid gesture! Please enter: rock, paper, or scissors');
      return;
    }
    
    // Check if gesture limit reached
    if (gestureCounts[gesture] >= MAX_IMAGES) {
      alert(`${gesture.charAt(0).toUpperCase() + gesture.slice(1)} limit reached (${MAX_IMAGES}/${MAX_IMAGES})! Please upload a different gesture.`);
      return;
    }
    
    // Construct full image name
    const fullImageName = `v${version}_${gesture}`;
    
    try {
      // Upload to backend
      const response = await fetch('http://localhost:8000/api/images/upload', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          image_name: fullImageName,
          image_data: capturedImage,
        }),
      });
      
      const data = await response.json();
      
      if (!response.ok) {
        throw new Error(data.detail || 'Upload failed');
      }
      
      console.log('Image uploaded successfully:', data);
      
      // Update count based on the gesture entered
      const newGestureCounts = {
        ...gestureCounts,
        [gesture]: gestureCounts[gesture] + 1
      };
      const newTotalCount = newGestureCounts.scissors + newGestureCounts.rock + newGestureCounts.paper;
      
      // Increment count
      setGestureCounts(newGestureCounts);
      
      // Reset capture state
      setCapturedImage(null);
      setShowNamePopup(false);
      setImageName('');
      
      // Check if all images are collected
      if (newTotalCount >= totalMax) {
        setShowCompletionPopup(true);
      }
    } catch (error) {
      console.error('Upload error:', error);
      alert(`Upload failed: ${error.message}`);
    }
  };

  const handleTrainMe = async () => {
    setIsTraining(true);
    setTrainingError(null);
    
    try {
      const response = await fetch(`http://localhost:8000/api/training/train/V${version}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      const data = await response.json();
      
      if (!response.ok) {
        throw new Error(data.detail?.message || data.detail?.error || 'Training failed');
      }
      
      console.log('Training completed:', data);
      
      // Stop camera stream
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
      }
      
      // Notify parent that training is complete
      if (onTrainingComplete) {
        onTrainingComplete(version, data);
      }
      
      onClose();
    } catch (error) {
      console.error('Training error:', error);
      setTrainingError(error.message);
    } finally {
      setIsTraining(false);
    }
  };

  const handleCancelCapture = () => {
    setCapturedImage(null);
    setShowNamePopup(false);
    setImageName('');
  };

  const handleClose = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
    }
    onClose();
  };

  return (
    <div className="modal-overlay">
      <div className="modal-container">
        <div className="modal-header">
          <span className="modal-title">Training Session</span>
          <button className="modal-close-btn" onClick={handleClose}>×</button>
        </div>

        <div className="modal-body">
          <h2 className="upload-title">Upload images to train me!</h2>
          <p className="upload-subtitle">
            Choose a gesture button, then capture and upload {MAX_IMAGES} images for each gesture.
          </p>

          <div className="gesture-buttons">
            {gestures.map((gesture) => (
              <button
                key={gesture.id}
                className={`gesture-btn gesture-btn-${gesture.color} ${
                  selectedGesture === gesture.id ? 'selected' : ''
                }`}
                onClick={() => setSelectedGesture(gesture.id)}
              >
                <span className="gesture-name">{gesture.name}</span>
                <span className="gesture-count">
                  {gestureCounts[gesture.id]}/{MAX_IMAGES}
                </span>
              </button>
            ))}
          </div>

          <div className="capture-area">
            <div className="webcam-section">
              <div className="webcam-container">
                {cameraEnabled ? (
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    className="webcam-video"
                  />
                ) : (
                  <div className="webcam-placeholder">
                    <p className="webcam-title">Webcam Preview</p>
                    <p className="webcam-hint">Click enable camera to start.</p>
                    <button className="enable-camera-btn" onClick={enableCamera}>
                      Enable Camera
                    </button>
                  </div>
                )}
              </div>
              <div className="camera-selector">
                <label>Camera:</label>
                <select
                  value={selectedCamera}
                  onChange={(e) => handleCameraChange(e.target.value)}
                >
                  {cameras.map((camera) => (
                    <option key={camera.deviceId} value={camera.deviceId}>
                      {camera.label || `Camera ${camera.deviceId.slice(0, 8)}`}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="action-section">
              <div className="btn-wrapper">
                <button
                  className={`action-btn capture-btn ${selectedGesture && cameraEnabled ? 'enabled' : ''}`}
                  onClick={handleCapture}
                  disabled={!cameraEnabled || !selectedGesture}
                >
                  Capture
                </button>
                {(!cameraEnabled || !selectedGesture) && (
                  <span className="tooltip">
                    {!selectedGesture ? 'Select a gesture first' : 'Enable camera first'}
                  </span>
                )}
              </div>
              <p className="action-hint">
                {selectedGesture 
                  ? `Capturing for: ${selectedGesture.charAt(0).toUpperCase() + selectedGesture.slice(1)}`
                  : 'Pick a gesture to see progress.'}
              </p>
            </div>
          </div>
        </div>

        <div className="modal-footer">
          <span className="total-count">Total: {totalCount}/{totalMax}</span>
          <button className="close-btn" onClick={handleClose}>Close</button>
        </div>
      </div>

      {/* Hidden canvas for capturing frames */}
      <canvas ref={canvasRef} style={{ display: 'none' }} />

      {/* Name Image Popup */}
      {showNamePopup && (
        <div className="name-popup-overlay">
          <div className="name-popup">
            <h3 className="name-popup-title">Name this image</h3>
            <div className="captured-preview">
              <img src={capturedImage} alt="Captured" />
            </div>
            <div className="name-input-wrapper">
              <span className="name-prefix">V{version}_</span>
              <input
                type="text"
                className="name-input gesture-input"
                value={imageName}
                onChange={(e) => setImageName(e.target.value.toLowerCase())}
                placeholder="rock / paper / scissors"
                autoFocus
              />
            </div>
            <p className="name-hint">Enter gesture: rock, paper, or scissors</p>
            <div className="name-popup-buttons">
              <button className="popup-btn popup-btn-cancel" onClick={handleCancelCapture}>
                Cancel
              </button>
              <button className="popup-btn popup-btn-save" onClick={handleSaveImage}>
                Save & Upload
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Completion Popup - All Images Collected */}
      {showCompletionPopup && (
        <div className="completion-popup-overlay">
          <div className="completion-popup">
            {isTraining ? (
              <>
                <div className="training-spinner"></div>
                <h2 className="completion-title">Training Your AI...</h2>
                <p className="completion-message">
                  Jetson is learning from your gestures.<br />
                  This may take a minute. Please wait!
                </p>
              </>
            ) : (
              <>
                <div className="completion-confetti">🎉</div>
                <h2 className="completion-title">Awesome Job!</h2>
                <p className="completion-message">
                  You've uploaded all {totalMax} photos!<br />
                  Your AI is ready to learn from your gestures.
                </p>
                <div className="completion-stats">
                  <span className="stat">✌️ Scissors: {gestureCounts.scissors}</span>
                  <span className="stat">✊ Rock: {gestureCounts.rock}</span>
                  <span className="stat">✋ Paper: {gestureCounts.paper}</span>
                </div>
                {trainingError && (
                  <p className="training-error">Error: {trainingError}</p>
                )}
                <button className="train-me-btn" onClick={handleTrainMe} disabled={isTraining}>
                  <span className="train-me-icon">🤖</span>
                  Train Me!
                </button>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default TrainingModal;
