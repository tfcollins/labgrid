import React from 'react';

function Dashboard({ stats, resources, places, exporters }) {
  if (!stats) {
    return <div className="card">Loading statistics...</div>;
  }

  const availableResources = resources.filter(r => !r.acquired);
  const acquiredPlaces = Object.values(places).filter(p => p.acquired);

  return (
    <div>
      <h2>Dashboard</h2>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">Total Resources</div>
          <div className="stat-value">{stats.resources?.total || 0}</div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Available Resources</div>
          <div className="stat-value" style={{ color: '#4caf50' }}>
            {stats.resources?.available || 0}
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Total Places</div>
          <div className="stat-value">{stats.places?.total || 0}</div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Acquired Places</div>
          <div className="stat-value" style={{ color: '#ff9800' }}>
            {stats.places?.acquired || 0}
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Active Exporters</div>
          <div className="stat-value">{stats.exporters?.total || 0}</div>
        </div>
      </div>

      <div className="card">
        <h3>Recent Activity</h3>
        {acquiredPlaces.length > 0 ? (
          <div>
            <p><strong>Currently Acquired Places:</strong></p>
            <ul>
              {acquiredPlaces.map((place) => (
                <li key={place.name}>
                  <strong>{place.name}</strong> - acquired by {place.acquired}
                </li>
              ))}
            </ul>
          </div>
        ) : (
          <p>No places currently acquired</p>
        )}
      </div>

      <div className="card">
        <h3>System Status</h3>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
          <div>
            <p><strong>Available Resources:</strong></p>
            <p>{availableResources.length} resources ready for use</p>
          </div>
          <div>
            <p><strong>Exporters Online:</strong></p>
            <p>{Object.keys(exporters).length} exporters connected</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
