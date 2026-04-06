import { useNavigate } from 'react-router-dom';
import './HomePage.css';

function HomePage() {
  const navigate = useNavigate();

  return (
    <div className="home-container">
      <div className="home-content">
        <span className="badge">JETSON PLAYLAB</span>
        
        <h1 className="home-title">
          Welcome, young explorers! Let's{' '}
          <span className="gradient-learn">learn</span>
          {' '}and{' '}
          <span className="gradient-build">build</span>
          {' '}with Jetson.
        </h1>
        
        <p className="home-subtitle">
          Play Rock–Paper–Scissors, test your skills, and discover
          how smart robots think. Ready to have fun?
        </p>
        
        <div className="home-buttons">
          <button className="btn btn-learn" onClick={() => navigate('/learn')}>
            Learn
          </button>
          <button className="btn btn-build">Build</button>
        </div>
      </div>
    </div>
  );
}

export default HomePage;
