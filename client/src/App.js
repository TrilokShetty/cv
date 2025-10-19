import React, { useState, useEffect, useCallback } from 'react';
import './App.css';

const API_URL = 'http://127.0.0.1:5000/api/status';
// Add the URL for your video feed
const VIDEO_URL = 'http://127.0.0.1:5000/video_feed';

export default function App() {
  const [parkingData, setParkingData] = useState({ freeSlotsCount: 0, freeSlots: [] });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(new Date());

  const getParkingData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetch(API_URL);
      if (!response.ok) {
        throw new Error(`HTTP error! Status: ${response.status}`);
      }
      const data = await response.json();

      const freeSlots = Object.entries(data.slot_details)
        .filter(([, status]) => status === 'available')
        .map(([slotId]) => slotId)
        .sort((a, b) => parseInt(a.substring(1)) - parseInt(b.substring(1)));

      setParkingData({
        freeSlotsCount: data.available_slots,
        freeSlots,
      });
      setLastUpdated(new Date());
    } catch (err) {
      setError('Failed to connect to the parking server. Please ensure the backend is running.');
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    getParkingData();
    const intervalId = setInterval(getParkingData, 5000);
    return () => clearInterval(intervalId);
  }, [getParkingData]);

  const LoadingSpinner = () => (
    <div className="loading-spinner-container">
      <div className="loading-spinner"></div>
      <p>Checking for free slots...</p>
    </div>
  );

  const ErrorMessage = ({ message }) => (
    <div className="error-message">{message}</div>
  );

  const AvailableSlotsGrid = ({ slots }) => {
    if (slots.length === 0) {
      return <p className="no-slots-message">No slots are currently available.</p>;
    }
    return (
      <div className="slots-grid">
        {slots.map(slot => (
          <div key={slot} className="slot-item">{slot}</div>
        ))}
      </div>
    );
  };

  return (
    // The main container now manages the two-column layout
    <div className="app-container">
      {/* Panel 1: Parking Status */}
      <div className="content-panel">
        <div className="parking-card">
          <header className="card-header">
            <div>
              <h1>Parking Status</h1>
              <p>Live from CV Backend</p>
            </div>
            <button onClick={getParkingData} className="refresh-button" disabled={isLoading}>
              {isLoading ? 'Refreshing...' : 'Refresh'}
            </button>
          </header>

          <main className="card-main">
            <div className="status-display">
              <p>Slots Available</p>
              <h2>{isLoading ? '-' : parkingData.freeSlotsCount}</h2>
            </div>

            <div className="slots-section">
              <h3>Available Slot Numbers</h3>
              {isLoading ? (
                <LoadingSpinner />
              ) : error ? (
                <ErrorMessage message={error} />
              ) : (
                <AvailableSlotsGrid slots={parkingData.freeSlots} />
              )}
            </div>
          </main>

          <footer className="card-footer">
            <p className="footer-text">Last updated: {lastUpdated.toLocaleTimeString()}</p>
          </footer>
        </div>
      </div>

      {/* Panel 2: Video Feed */}
      <div className="content-panel">
        <div className="video-card">
           <header className="card-header">
             <div>
                <h1>Live Video Feed</h1>
                <p>Real-time stream from parking camera</p>
             </div>
           </header>
           <main className="card-main">
              <img src={VIDEO_URL} alt="Live Parking Feed" className="video-feed" />
           </main>
        </div>
      </div>
    </div>
  );
}