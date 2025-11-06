# Labgrid Web UI - Architecture Overview

This document explains the technical architecture of the labgrid web UI plugin.

## High-Level Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                         Browser (Client)                       │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │                  React Application                        │ │
│  │  ┌─────────┐  ┌─────────────┐  ┌────────────────────┐  │ │
│  │  │Dashboard│  │ResourceList │  │   PlaceManager     │  │ │
│  │  └─────────┘  └─────────────┘  └────────────────────┘  │ │
│  │       │               │                    │             │ │
│  │       └───────────────┴────────────────────┘             │ │
│  │                       │                                   │ │
│  │              ┌────────▼─────────┐                        │ │
│  │              │  API Service     │                        │ │
│  │              │  (axios)         │                        │ │
│  │              └────────┬─────────┘                        │ │
│  │                       │                                   │ │
│  │              ┌────────▼─────────┐                        │ │
│  │              │  Socket Service  │                        │ │
│  │              │  (Socket.IO)     │                        │ │
│  │              └────────┬─────────┘                        │ │
│  └───────────────────────┼──────────────────────────────────┘ │
└─────────────────────────┼────────────────────────────────────┘
                          │
          HTTP/HTTPS      │       WebSocket
          REST API        │       (Real-time)
                          │
┌─────────────────────────▼────────────────────────────────────┐
│                   Flask Web Server                            │
│  ┌──────────────────────────────────────────────────────────┐│
│  │                   API Endpoints                           ││
│  │  GET  /api/resources          GET  /api/places          ││
│  │  POST /api/places/:id/acquire GET  /api/exporters       ││
│  │  POST /api/places/:id/release GET  /api/stats           ││
│  └────────────────────┬──────────────────────────────────────┘│
│                       │                                        │
│  ┌────────────────────▼──────────────────────────────────────┐│
│  │              Coordinator Client                           ││
│  │              (gRPC wrapper)                               ││
│  └────────────────────┬──────────────────────────────────────┘│
└───────────────────────┼────────────────────────────────────────┘
                        │
                    gRPC
               (port 20408)
                        │
┌───────────────────────▼────────────────────────────────────────┐
│              Labgrid Coordinator Service                       │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │                  Resource Management                      │ │
│  │                  Place Management                         │ │
│  │                  Exporter Registry                        │ │
│  └──────────────────────┬────────────────────────────────────┘ │
└────────────────────────┼────────────────────────────────────────┘
                         │
                         │ gRPC
                         │
        ┌────────────────┴────────────────┐
        │                                 │
┌───────▼────────┐               ┌───────▼────────┐
│   Exporter 1   │               │   Exporter 2   │
│  ┌──────────┐  │               │  ┌──────────┐  │
│  │Resources │  │               │  │Resources │  │
│  └──────────┘  │               │  └──────────┘  │
└────────────────┘               └────────────────┘
```

## Component Breakdown

### Frontend (React)

**Technology Stack:**
- React 18 with Hooks
- axios for HTTP requests
- Socket.IO client for WebSocket
- CSS3 for styling

**Components:**

1. **App.js**: Main application container
   - Manages global state (resources, places, exporters)
   - Handles WebSocket connection
   - Routes between views
   - Periodic data refresh

2. **Dashboard.js**: Overview statistics
   - Resource counts
   - Place status
   - Exporter counts
   - Recent activity

3. **ResourceList.js**: Resource browser
   - Table view of all resources
   - Filtering by exporter, class, status
   - Resource parameter display

4. **PlaceManager.js**: Place control
   - List of configured places
   - Acquire/release actions
   - Place status and metadata

5. **ExporterView.js**: Exporter status
   - Connected exporters
   - Resources per exporter
   - Health indicators

**Services:**

- **api.js**: REST API client
  - GET/POST request wrappers
  - Error handling
  - Response parsing

- **socket.js**: WebSocket client
  - Socket.IO connection management
  - Auto-reconnection
  - Event handlers

### Backend (Flask)

**Technology Stack:**
- Flask 3.0+ web framework
- Flask-SocketIO for WebSocket
- Flask-CORS for cross-origin requests
- gRPC client for coordinator communication

**Modules:**

1. **server.py**: Main Flask application
   - App initialization
   - Route serving (frontend files)
   - WebSocket event handling
   - Background update thread
   - CLI entry point

2. **api.py**: REST API implementation
   - `/api/resources` - Resource queries
   - `/api/places` - Place management
   - `/api/exporters` - Exporter status
   - `/api/stats` - Summary statistics
   - Error handling and validation

3. **coordinator_client.py**: gRPC wrapper
   - High-level coordinator API
   - Connection management
   - Request/response translation
   - Error handling

### Communication Patterns

#### REST API (HTTP)

Client → Flask:
```
GET /api/resources
→ 200 OK
{
  "resources": [
    {
      "exporter": "exporter1",
      "group": "group1",
      "cls": "NetworkSerialPort",
      "params": {...},
      "acquired": null
    }
  ]
}
```

#### WebSocket (Real-time Updates)

Flask → Clients:
```javascript
// Every 5 seconds (background thread)
socket.emit('resources_update', {
  resources: [...]
});

socket.emit('places_update', {
  places: {...}
});
```

Clients → Flask:
```javascript
// Client requests immediate update
socket.emit('request_update');
```

#### gRPC (Coordinator Communication)

Flask → Coordinator:
```python
# Get resources
request = GetResourcesRequest()
response = stub.GetResources(request)

# Acquire place
request = AcquirePlaceRequest(placename="main")
response = stub.AcquirePlace(request)
```

## Data Flow

### Initialization Sequence

1. User opens browser → React app loads
2. React calls API endpoints to fetch initial data
3. React establishes WebSocket connection
4. Flask connects to coordinator via gRPC (if not already connected)
5. Background thread starts periodic updates

### Update Cycle

```
Background Thread (Flask)
  ↓ (every 5 seconds)
Query Coordinator via gRPC
  ↓
Get resources, places, exporters
  ↓
Emit WebSocket events
  ↓
React receives events
  ↓
Update component state
  ↓
UI re-renders
```

### User Action Flow

```
User clicks "Acquire Place"
  ↓
React calls api.acquirePlace()
  ↓
axios POST /api/places/main/acquire
  ↓
Flask receives request
  ↓
coordinator_client.acquire_place()
  ↓
gRPC AcquirePlaceRequest → Coordinator
  ↓
Coordinator updates state
  ↓
Flask returns success response
  ↓
React refreshes data
  ↓
UI shows place as acquired
```

## Scalability Considerations

### Current Design

- **Single Flask process**: Handles all requests
- **Background thread**: Updates every 5 seconds
- **WebSocket**: One connection per browser tab
- **gRPC**: Single connection to coordinator

### Limitations

- **Not horizontally scalable**: Flask process state
- **WebSocket connections**: Limited by process/server
- **Memory**: Grows with number of connections

### Scaling Strategies

For production deployment with many users:

1. **Add Nginx reverse proxy**
   - SSL termination
   - Static file serving
   - Load balancing

2. **Use Redis for session storage**
   - Shared state across Flask processes
   - WebSocket pub/sub

3. **Separate WebSocket server**
   - Dedicated Socket.IO server
   - Scale independently from API

4. **Add caching**
   - Redis cache for coordinator responses
   - Reduce gRPC load
   - Faster API responses

Example architecture for 100+ concurrent users:

```
                    ┌──────────┐
                    │  Nginx   │
                    └────┬─────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
    ┌────▼────┐     ┌────▼────┐    ┌────▼────┐
    │Flask 1  │     │Flask 2  │    │Flask 3  │
    └────┬────┘     └────┬────┘    └────┬────┘
         │               │               │
         └───────────────┼───────────────┘
                         │
                    ┌────▼─────┐
                    │  Redis   │
                    └────┬─────┘
                         │
                    ┌────▼──────────┐
                    │  Coordinator  │
                    └───────────────┘
```

## Security Considerations

### Current Implementation

⚠️ **NO AUTHENTICATION** - Development only!

The web UI has NO built-in authentication. Anyone who can access the web server can:
- View all resources
- Acquire/release places
- See all coordinator data

### Production Recommendations

1. **Reverse proxy with auth**
   ```nginx
   location / {
       auth_basic "Labgrid";
       auth_basic_user_file /etc/nginx/.htpasswd;
       proxy_pass http://localhost:5000;
   }
   ```

2. **Network isolation**
   - VPN or private network only
   - Firewall rules
   - SSH tunnels

3. **Add authentication middleware**
   - Flask-Login
   - OAuth2/OIDC
   - API tokens

4. **Audit logging**
   - Log all acquire/release actions
   - Track user activity
   - Alert on suspicious actions

## Performance Characteristics

### Response Times (typical)

- **API Requests**: 10-50ms (depends on coordinator)
- **WebSocket Updates**: 5-10ms broadcast
- **Page Load**: 100-300ms (after React build)
- **gRPC to Coordinator**: 5-20ms

### Resource Usage

- **Memory**: ~50-100 MB per Flask process
- **CPU**: <5% idle, ~20% during updates
- **Network**: ~1-10 KB/s per client (WebSocket)

### Bottlenecks

1. **Coordinator gRPC**: Rate limit if many clients
2. **WebSocket scaling**: ~1000 connections per process
3. **Browser rendering**: Large resource tables (>1000 items)

## Extension Points

### Adding New API Endpoints

```python
# labgrid_webui/api.py
@api_bp.route('/custom-action', methods=['POST'])
def custom_action():
    # Your logic here
    return jsonify({'result': 'success'})
```

### Adding New React Components

```javascript
// frontend-src/src/components/CustomView.js
import React from 'react';

function CustomView({ data }) {
  return <div>Custom UI</div>;
}

export default CustomView;
```

Then import in App.js and add to navigation.

### Custom WebSocket Events

```python
# labgrid_webui/server.py
socketio.emit('custom_event', {'data': 'value'})
```

```javascript
// frontend-src/src/App.js
socket.on('custom_event', (data) => {
  console.log('Custom event:', data);
});
```

## Testing

### Backend Tests

```bash
pytest tests/test_api.py
pytest tests/test_coordinator_client.py
```

### Frontend Tests

```bash
cd frontend-src
npm test
```

### Integration Tests

```bash
# Start coordinator
labgrid-coordinator &

# Start web UI
labgrid-webui &

# Run tests
pytest tests/test_integration.py
```

## Deployment

### Docker

```dockerfile
FROM python:3.11
RUN apt-get update && apt-get install -y nodejs npm
WORKDIR /app
COPY . .
RUN pip install -e .
RUN cd frontend-src && npm install && npm run build
EXPOSE 5000
CMD ["labgrid-webui"]
```

### systemd

See QUICKSTART.md for systemd service example.

## Future Enhancements

Potential improvements:

- [ ] User authentication
- [ ] Role-based access control
- [ ] Historical data/metrics
- [ ] Resource reservation queue
- [ ] Email/Slack notifications
- [ ] Mobile-responsive design
- [ ] Dark mode
- [ ] Multi-language support
- [ ] GraphQL API
- [ ] Kubernetes deployment

## References

- [Flask Documentation](https://flask.palletsprojects.com/)
- [React Documentation](https://react.dev/)
- [Socket.IO Documentation](https://socket.io/)
- [gRPC Python](https://grpc.io/docs/languages/python/)
- [Labgrid Documentation](https://labgrid.readthedocs.io/)
