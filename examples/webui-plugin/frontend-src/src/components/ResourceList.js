import React, { useState } from 'react';

function ResourceList({ resources }) {
  const [filter, setFilter] = useState({ exporter: '', cls: '', status: 'all' });

  const filteredResources = resources.filter(resource => {
    if (filter.exporter && resource.exporter !== filter.exporter) return false;
    if (filter.cls && resource.cls !== filter.cls) return false;
    if (filter.status === 'available' && resource.acquired) return false;
    if (filter.status === 'acquired' && !resource.acquired) return false;
    return true;
  });

  const exporters = [...new Set(resources.map(r => r.exporter))].sort();
  const classes = [...new Set(resources.map(r => r.cls))].sort();

  return (
    <div>
      <h2>Resources ({filteredResources.length})</h2>

      <div className="card">
        <h3>Filters</h3>
        <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
          <div>
            <label>Exporter: </label>
            <select
              value={filter.exporter}
              onChange={(e) => setFilter({...filter, exporter: e.target.value})}
            >
              <option value="">All</option>
              {exporters.map(exp => (
                <option key={exp} value={exp}>{exp}</option>
              ))}
            </select>
          </div>

          <div>
            <label>Class: </label>
            <select
              value={filter.cls}
              onChange={(e) => setFilter({...filter, cls: e.target.value})}
            >
              <option value="">All</option>
              {classes.map(cls => (
                <option key={cls} value={cls}>{cls}</option>
              ))}
            </select>
          </div>

          <div>
            <label>Status: </label>
            <select
              value={filter.status}
              onChange={(e) => setFilter({...filter, status: e.target.value})}
            >
              <option value="all">All</option>
              <option value="available">Available</option>
              <option value="acquired">Acquired</option>
            </select>
          </div>

          <button
            className="btn btn-primary"
            onClick={() => setFilter({ exporter: '', cls: '', status: 'all' })}
          >
            Clear Filters
          </button>
        </div>
      </div>

      <div className="card">
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Exporter</th>
                <th>Group</th>
                <th>Name</th>
                <th>Class</th>
                <th>Parameters</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {filteredResources.length === 0 ? (
                <tr>
                  <td colSpan="6" style={{ textAlign: 'center', padding: '2rem' }}>
                    No resources found
                  </td>
                </tr>
              ) : (
                filteredResources.map((resource, idx) => (
                  <tr key={idx}>
                    <td><code>{resource.exporter}</code></td>
                    <td><code>{resource.group}</code></td>
                    <td><code>{resource.name}</code></td>
                    <td><strong>{resource.cls}</strong></td>
                    <td>
                      <code style={{ fontSize: '0.85em' }}>
                        {JSON.stringify(resource.params)}
                      </code>
                    </td>
                    <td>
                      {resource.acquired ? (
                        <span className="badge acquired">
                          Acquired by {resource.acquired}
                        </span>
                      ) : (
                        <span className="badge available">Available</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default ResourceList;
