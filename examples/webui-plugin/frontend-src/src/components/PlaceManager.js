import React from 'react';

function PlaceManager({ places, onAcquire, onRelease }) {
  const placeList = Object.values(places);

  return (
    <div>
      <h2>Places ({placeList.length})</h2>

      <div className="card">
        <p>
          Places define collections of resources that can be acquired for exclusive use.
          Acquire a place to reserve its resources.
        </p>
      </div>

      {placeList.length === 0 ? (
        <div className="card">
          <p>No places configured. Define places in the coordinator configuration.</p>
        </div>
      ) : (
        placeList.map((place) => (
          <div key={place.name} className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
              <div style={{ flex: 1 }}>
                <h3>{place.name}</h3>
                {place.comment && <p><em>{place.comment}</em></p>}

                {place.aliases && place.aliases.length > 0 && (
                  <p><strong>Aliases:</strong> {place.aliases.join(', ')}</p>
                )}

                <div style={{ marginTop: '1rem' }}>
                  <strong>Resource Matches:</strong>
                  <ul>
                    {place.matches && place.matches.map((match, idx) => (
                      <li key={idx}>
                        <code>{JSON.stringify(match)}</code>
                      </li>
                    ))}
                  </ul>
                </div>

                {place.acquired_resources && place.acquired_resources.length > 0 && (
                  <div style={{ marginTop: '1rem' }}>
                    <strong>Acquired Resources:</strong>
                    <ul>
                      {place.acquired_resources.map((res, idx) => (
                        <li key={idx}><code>{res}</code></li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              <div style={{ marginLeft: '2rem', textAlign: 'right' }}>
                {place.acquired ? (
                  <div>
                    <span className="badge acquired" style={{ display: 'block', marginBottom: '1rem' }}>
                      Acquired by {place.acquired}
                    </span>
                    <button
                      className="btn btn-danger"
                      onClick={() => onRelease(place.name)}
                    >
                      Release
                    </button>
                  </div>
                ) : (
                  <div>
                    <span className="badge available" style={{ display: 'block', marginBottom: '1rem' }}>
                      Available
                    </span>
                    <button
                      className="btn btn-primary"
                      onClick={() => onAcquire(place.name)}
                    >
                      Acquire
                    </button>
                  </div>
                )}
              </div>
            </div>

            <div style={{ marginTop: '1rem', paddingTop: '1rem', borderTop: '1px solid #eee', fontSize: '0.85rem', color: '#666' }}>
              Created: {new Date(place.created * 1000).toLocaleString()} |
              Changed: {new Date(place.changed * 1000).toLocaleString()}
            </div>
          </div>
        ))
      )}
    </div>
  );
}

export default PlaceManager;
