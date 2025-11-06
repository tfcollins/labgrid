import React, { useState, useEffect } from 'react';
import './App.css';
import api from './services/api';
import { connectSocket, disconnectSocket } from './services/socket';
import Dashboard from './components/Dashboard';
import ResourceList from './components/ResourceList';
import PlaceManager from './components/PlaceManager';
import ExporterView from './components/ExporterView';

function App() {
  const [view, setView] = useState('dashboard');
  const [resources, setResources] = useState([]);
  const [places, setPlaces] = useState({});
  const [exporters, setExporters] = useState({});
  const [stats, setStats] = useState(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState(null);

  // Load data from API
  const loadData = async () => {
    try {
      const [resourcesResp, placesResp, exportersResp, statsResp] = await Promise.all([
        api.getResources(),
        api.getPlaces(),
        api.getExporters(),
        api.getStats()
      ]);

      setResources(resourcesResp.resources || []);
      setPlaces(placesResp.places || {});
      setExporters(exportersResp.exporters || {});
      setStats(statsResp);
      setConnected(true);
      setError(null);
    } catch (err) {
      console.error('Error loading data:', err);
      setError(err.message);
      setConnected(false);
    }
  };

  // Initialize on mount
  useEffect(() => {
    loadData();

    // Set up WebSocket
    const socket = connectSocket();

    socket.on('connect', () => {
      console.log('WebSocket connected');
      setConnected(true);
    });

    socket.on('disconnect', () => {
      console.log('WebSocket disconnected');
      setConnected(false);
    });

    socket.on('resources_update', (data) => {
      setResources(data.resources || []);
    });

    socket.on('places_update', (data) => {
      setPlaces(data.places || {});
    });

    socket.on('exporters_update', (data) => {
      setExporters(data.exporters || {});
    });

    // Cleanup on unmount
    return () => {
      disconnectSocket();
    };
  }, []);

  // Refresh data manually
  const handleRefresh = () => {
    loadData();
  };

  // Handle place actions
  const handleAcquirePlace = async (placeName) => {
    try {
      await api.acquirePlace(placeName);
      await loadData(); // Refresh
    } catch (err) {
      alert(`Failed to acquire place: ${err.message}`);
    }
  };

  const handleReleasePlace = async (placeName) => {
    try {
      await api.releasePlace(placeName);
      await loadData(); // Refresh
    } catch (err) {
      alert(`Failed to release place: ${err.message}`);
    }
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>🔬 Labgrid Web UI</h1>
        <div className="header-controls">
          <div className="status">
            <span className={`status-dot ${connected ? 'connected' : 'disconnected'}`}></span>
            <span>{connected ? 'Connected' : 'Disconnected'}</span>
          </div>
          <button onClick={handleRefresh} className="refresh-btn">
            🔄 Refresh
          </button>
        </div>
      </header>

      <nav className="App-nav">
        <button
          className={view === 'dashboard' ? 'active' : ''}
          onClick={() => setView('dashboard')}
        >
          📊 Dashboard
        </button>
        <button
          className={view === 'resources' ? 'active' : ''}
          onClick={() => setView('resources')}
        >
          📦 Resources
        </button>
        <button
          className={view === 'places' ? 'active' : ''}
          onClick={() => setView('places')}
        >
          🎯 Places
        </button>
        <button
          className={view === 'exporters' ? 'active' : ''}
          onClick={() => setView('exporters')}
        >
          📡 Exporters
        </button>
      </nav>

      <main className="App-main">
        {error && (
          <div className="error-banner">
            ⚠️ Error: {error}
          </div>
        )}

        {view === 'dashboard' && (
          <Dashboard
            stats={stats}
            resources={resources}
            places={places}
            exporters={exporters}
          />
        )}

        {view === 'resources' && (
          <ResourceList resources={resources} />
        )}

        {view === 'places' && (
          <PlaceManager
            places={places}
            onAcquire={handleAcquirePlace}
            onRelease={handleReleasePlace}
          />
        )}

        {view === 'exporters' && (
          <ExporterView exporters={exporters} resources={resources} />
        )}
      </main>

      <footer className="App-footer">
        <p>
          Labgrid Web UI v0.1.0 |{' '}
          <a href="https://labgrid.readthedocs.io/" target="_blank" rel="noopener noreferrer">
            Documentation
          </a>
        </p>
      </footer>
    </div>
  );
}

export default App;
