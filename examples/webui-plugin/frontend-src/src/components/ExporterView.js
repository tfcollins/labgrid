import React from 'react';

function ExporterView({ exporters, resources }) {
  const exporterList = Object.values(exporters);

  return (
    <div>
      <h2>Exporters ({exporterList.length})</h2>

      <div className="card">
        <p>
          Exporters are services running on machines with physical hardware that make
          resources available to the coordinator.
        </p>
      </div>

      {exporterList.length === 0 ? (
        <div className="card">
          <p>No exporters connected. Start exporters to make resources available.</p>
        </div>
      ) : (
        exporterList.map((exporter) => {
          const exporterResources = resources.filter(r => r.exporter === exporter.name);
          const availableResources = exporterResources.filter(r => !r.acquired);

          return (
            <div key={exporter.name} className="card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
                <div style={{ flex: 1 }}>
                  <h3>{exporter.name}</h3>
                  {exporter.address && <p><strong>Address:</strong> {exporter.address}</p>}

                  <div style={{ marginTop: '1rem' }}>
                    <strong>Groups:</strong>{' '}
                    {exporter.groups && exporter.groups.length > 0 ? (
                      <span>{exporter.groups.join(', ')}</span>
                    ) : (
                      <span>None</span>
                    )}
                  </div>
                </div>

                <div style={{ textAlign: 'right' }}>
                  <div className="stat-card" style={{ minWidth: '150px' }}>
                    <div className="stat-label">Resources</div>
                    <div className="stat-value" style={{ fontSize: '2rem' }}>
                      {exporterResources.length}
                    </div>
                    <div style={{ fontSize: '0.85rem', color: '#666', marginTop: '0.5rem' }}>
                      {availableResources.length} available
                    </div>
                  </div>
                </div>
              </div>

              {exporterResources.length > 0 && (
                <div style={{ marginTop: '1.5rem' }}>
                  <strong>Resources:</strong>
                  <div className="table-container" style={{ marginTop: '0.5rem' }}>
                    <table>
                      <thead>
                        <tr>
                          <th>Group</th>
                          <th>Name</th>
                          <th>Class</th>
                          <th>Status</th>
                        </tr>
                      </thead>
                      <tbody>
                        {exporterResources.map((resource, idx) => (
                          <tr key={idx}>
                            <td><code>{resource.group}</code></td>
                            <td><code>{resource.name}</code></td>
                            <td><strong>{resource.cls}</strong></td>
                            <td>
                              {resource.acquired ? (
                                <span className="badge acquired">Acquired</span>
                              ) : (
                                <span className="badge available">Available</span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          );
        })
      )}
    </div>
  );
}

export default ExporterView;
