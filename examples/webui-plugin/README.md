# Labgrid Web UI Plugin

A React-based web interface for the labgrid coordinator that provides real-time visualization and management of resources, places, and exporters.

## Features

- 📊 **Real-time Dashboard**: Live view of all resources, places, and exporters
- 🔍 **Resource Browser**: Filter and search available resources
- 🎮 **Place Management**: Acquire, release, and manage places
- 📡 **Live Updates**: WebSocket-based real-time updates
- 🎨 **Modern UI**: React-based responsive interface
- 🔐 **Coordinator Integration**: Direct gRPC communication with coordinator

## Architecture

```
┌─────────────┐      HTTP/WS      ┌──────────────────┐      gRPC       ┌─────────────┐
│   Browser   │ ◄──────────────► │  Flask Server    │ ◄─────────────► │ Coordinator │
│  (React UI) │                   │  (labgrid_webui) │                 │   Service   │
└─────────────┘                   └──────────────────┘                 └─────────────┘
```

The plugin consists of:

1. **Flask Backend** (`labgrid_webui/server.py`): HTTP server providing REST API and serving React app
2. **Coordinator Client** (`labgrid_webui/coordinator_client.py`): gRPC client wrapper for coordinator communication
3. **REST API** (`labgrid_webui/api.py`): Endpoints for resource management
4. **React Frontend** (`frontend-src/`): Modern web interface
5. **WebSocket Updates** (Flask-SocketIO): Real-time event streaming

## Installation

### Prerequisites

- Python 3.9+
- Node.js 16+ and npm (for building frontend)
- Running labgrid coordinator

### Install Plugin

```bash
# Install plugin
pip install labgrid-webui

# Or from source
cd examples/webui-plugin
pip install -e .
```

### Build Frontend (Development)

```bash
cd examples/webui-plugin/frontend-src
npm install
npm run build
```

The built frontend is copied to `labgrid_webui/frontend/` and served by Flask.

## Usage

### Start Web UI

With coordinator running on default port (20408):

```bash
labgrid-webui
```

Custom coordinator address:

```bash
labgrid-webui --coordinator localhost:20408 --port 8080
```

Full options:

```bash
labgrid-webui --help
```

### Access UI

Open browser to: http://localhost:5000

## Features Guide

### Dashboard View

- **Overview**: Total resources, places, exporters
- **Status**: Real-time connection status
- **Quick Actions**: Common operations

### Resource Browser

- **List View**: All available resources with details
- **Filters**: By exporter, type, availability
- **Search**: Find resources by name or attributes
- **Details**: Click resource for full information

### Place Management

- **Available Places**: List of defined places
- **Acquire**: Reserve a place for exclusive use
- **Release**: Free a place for others
- **Status**: See who has acquired each place

### Exporter View

- **Active Exporters**: List of connected exporters
- **Resources**: Resources provided by each exporter
- **Health**: Connection status and uptime

### Real-time Updates

- **Auto-refresh**: Updates without page reload
- **WebSocket**: Instant notifications of changes
- **Connection Status**: Shows when coordinator disconnects

## API Endpoints

The plugin provides a REST API for programmatic access:

### GET /api/resources

List all resources:

```bash
curl http://localhost:5000/api/resources
```

Response:

```json
{
  "resources": [
    {
      "exporter": "exporter1",
      "group": "group1",
      "cls": "NetworkSerialPort",
      "params": {"port": "/dev/ttyUSB0"},
      "acquired": null
    }
  ]
}
```

### GET /api/places

List all places:

```bash
curl http://localhost:5000/api/places
```

### POST /api/places/<name>/acquire

Acquire a place:

```bash
curl -X POST http://localhost:5000/api/places/main/acquire
```

### POST /api/places/<name>/release

Release a place:

```bash
curl -X POST http://localhost:5000/api/places/main/release
```

### GET /api/exporters

List exporters:

```bash
curl http://localhost:5000/api/exporters
```

### WebSocket Events

Connect to `/socket.io` for real-time updates:

```javascript
const socket = io('http://localhost:5000');

socket.on('resource_update', (data) => {
  console.log('Resource changed:', data);
});

socket.on('place_update', (data) => {
  console.log('Place changed:', data);
});
```

## Development

### Backend Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run with auto-reload
FLASK_ENV=development labgrid-webui
```

### Frontend Development

```bash
cd frontend-src

# Install dependencies
npm install

# Development server with hot reload
npm start

# Production build
npm run build
```

The React dev server proxies API requests to Flask backend (configured in `package.json`).

### Project Structure

```
labgrid-webui/
├── pyproject.toml              # Python package config
├── labgrid_webui/
│   ├── __init__.py
│   ├── server.py               # Flask application
│   ├── api.py                  # REST API endpoints
│   ├── coordinator_client.py   # gRPC client wrapper
│   ├── events.py               # WebSocket event handling
│   └── frontend/               # Built React app (generated)
│       ├── index.html
│       └── static/
└── frontend-src/               # React source code
    ├── package.json
    ├── src/
    │   ├── App.js              # Main application
    │   ├── components/         # React components
    │   │   ├── Dashboard.js
    │   │   ├── ResourceList.js
    │   │   ├── PlaceManager.js
    │   │   └── ExporterView.js
    │   ├── services/
    │   │   ├── api.js          # API client
    │   │   └── socket.js       # WebSocket client
    │   └── index.js
    └── public/
        └── index.html
```

## Configuration

### Environment Variables

- `LABGRID_COORDINATOR`: Coordinator address (default: localhost:20408)
- `LABGRID_WEBUI_PORT`: Web server port (default: 5000)
- `LABGRID_WEBUI_DEBUG`: Enable debug mode (default: false)

### Example systemd Service

```ini
[Unit]
Description=Labgrid Web UI
After=network.target labgrid-coordinator.service
Requires=labgrid-coordinator.service

[Service]
Type=simple
User=labgrid
Environment=LABGRID_COORDINATOR=localhost:20408
ExecStart=/usr/local/bin/labgrid-webui --port 5000
Restart=always

[Install]
WantedBy=multi-user.target
```

## Security Considerations

### Authentication

This plugin does **not** include authentication. For production use:

1. **Use a reverse proxy** (nginx, Apache) with authentication
2. **Restrict network access** to trusted networks
3. **Use HTTPS** for encrypted communication
4. **Consider firewall rules** to limit access

Example nginx config with basic auth:

```nginx
server {
    listen 80;
    server_name labgrid.example.com;

    auth_basic "Labgrid Web UI";
    auth_basic_user_file /etc/nginx/.htpasswd;

    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /socket.io {
        proxy_pass http://localhost:5000/socket.io;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

### CORS

For development with separate frontend server, CORS is enabled. In production (serving built React app), CORS is not needed.

## Troubleshooting

### "Could not connect to coordinator"

Check:
1. Coordinator is running: `labgrid-coordinator --help`
2. Correct address: `--coordinator localhost:20408`
3. Firewall allows gRPC port (20408)

### Frontend not loading

Check:
1. Frontend was built: `cd frontend-src && npm run build`
2. Files exist in `labgrid_webui/frontend/`
3. Flask server is running

### WebSocket connection fails

Check:
1. WebSocket support in proxy (nginx: `proxy_set_header Upgrade $http_upgrade`)
2. Firewall allows WebSocket connections
3. CORS settings if using separate dev server

### Resource list empty

Check:
1. Exporters are connected to coordinator
2. Resources are properly exported
3. Coordinator gRPC address is correct

## Examples

### Monitoring Script

Monitor resources programmatically:

```python
import requests

def monitor_resources():
    resp = requests.get('http://localhost:5000/api/resources')
    resources = resp.json()['resources']

    available = [r for r in resources if not r['acquired']]
    print(f"Available resources: {len(available)}")

    for r in available:
        print(f"  - {r['cls']} on {r['exporter']}")

monitor_resources()
```

### Automated Place Management

```python
import requests
import time

def use_place_temporarily():
    # Acquire
    resp = requests.post('http://localhost:5000/api/places/main/acquire')
    if resp.status_code == 200:
        print("Place acquired")

        # Do work
        time.sleep(10)

        # Release
        requests.post('http://localhost:5000/api/places/main/release')
        print("Place released")

use_place_temporarily()
```

## Advanced Topics

### Custom UI Themes

The React app uses CSS variables for theming. Modify `frontend-src/src/App.css`:

```css
:root {
  --primary-color: #1976d2;
  --secondary-color: #dc004e;
  --background-color: #fafafa;
}
```

### Adding Custom API Endpoints

Extend `labgrid_webui/api.py`:

```python
@api_bp.route('/custom', methods=['GET'])
def custom_endpoint():
    # Your logic here
    return jsonify({'result': 'custom data'})
```

### WebSocket Custom Events

Emit custom events in `labgrid_webui/events.py`:

```python
from flask_socketio import emit

def notify_custom_event(data):
    socketio.emit('custom_event', data)
```

## Contributing

This plugin demonstrates:
- ✅ CLI command entry points
- ✅ gRPC client integration
- ✅ Full-stack application as plugin
- ✅ Real-time communication
- ✅ Modern web UI

Contributions welcome! Areas for improvement:
- Authentication/authorization
- Multi-user support
- Resource reservation queue
- Historical data/metrics
- Mobile-responsive improvements

## License

LGPL-2.1-or-later (same as labgrid)

## See Also

- [Labgrid Documentation](https://labgrid.readthedocs.io/)
- [Coordinator Documentation](https://labgrid.readthedocs.io/en/latest/usage.html#coordinator)
- [Plugin Development Guide](https://labgrid.readthedocs.io/en/latest/plugin_development.html)
