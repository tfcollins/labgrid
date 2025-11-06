# Labgrid Web UI - Quick Start Guide

Get the labgrid web UI running in 5 minutes!

## Prerequisites

- Python 3.9+
- Node.js 16+ and npm
- Running labgrid coordinator

## 1. Start the Coordinator

In one terminal:

```bash
# Install labgrid if not already installed
pip install labgrid

# Start coordinator
labgrid-coordinator
```

The coordinator will start on `localhost:20408` by default.

## 2. Start an Exporter (Optional but Recommended)

In another terminal, start an exporter to make resources available:

```bash
# Example: Export a serial port
labgrid-exporter example.yaml
```

Example `example.yaml`:

```yaml
example-exporter:
  NetworkSerialPort:
    port: /dev/ttyUSB0
    speed: 115200
```

## 3. Build the Frontend

```bash
cd examples/webui-plugin/frontend-src

# Install dependencies (first time only)
npm install

# Build the React app
npm run build
```

This builds the frontend and copies it to `labgrid_webui/frontend/`.

## 4. Install the Plugin

```bash
cd examples/webui-plugin

# Install plugin
pip install -e .
```

## 5. Start the Web UI

```bash
labgrid-webui
```

The web UI will start on http://localhost:5000

## 6. Open in Browser

Open your browser to: **http://localhost:5000**

You should see:
- Dashboard with statistics
- List of resources from your exporter
- Places (if configured)
- Connected exporters

## Next Steps

### Configure Places

Edit your coordinator configuration to add places:

```yaml
# /etc/labgrid/config.yaml or specify with -c
places:
  main:
    comment: "Main test place"
    matches:
      - cls: "NetworkSerialPort"
```

Restart coordinator:

```bash
labgrid-coordinator -c /etc/labgrid/config.yaml
```

### Try the API

Test the REST API:

```bash
# Get all resources
curl http://localhost:5000/api/resources

# Get statistics
curl http://localhost:5000/api/stats

# Acquire a place
curl -X POST http://localhost:5000/api/places/main/acquire

# Release a place
curl -X POST http://localhost:5000/api/places/main/release
```

### Development Mode

For frontend development with hot reload:

```bash
# Terminal 1: Start Flask backend
labgrid-webui

# Terminal 2: Start React dev server
cd frontend-src
npm start
```

React dev server runs on http://localhost:3000 and proxies API requests to Flask.

## Troubleshooting

### "Could not connect to coordinator"

Check:
1. Coordinator is running: `ps aux | grep labgrid-coordinator`
2. Correct address: `labgrid-webui --coordinator localhost:20408`
3. Firewall allows port 20408

### "Frontend not built"

Run:
```bash
cd frontend-src
npm install
npm run build
```

### Port already in use

Use a different port:
```bash
labgrid-webui --port 8080
```

### No resources showing

Check:
1. Exporter is running and connected to coordinator
2. Resources are properly configured in exporter YAML
3. Refresh the page or click "Refresh" button

## Features Overview

### Dashboard
- Real-time statistics
- Resource and place counts
- Active exporters
- Recent activity

### Resources View
- All available resources
- Filter by exporter, class, status
- Resource parameters and state

### Places View
- Acquire/release places
- See place configuration
- View acquired resources

### Exporters View
- Connected exporters
- Resources per exporter
- Exporter health status

## Configuration Options

Environment variables:

```bash
# Coordinator address
export LABGRID_COORDINATOR=localhost:20408

# Web UI port
export LABGRID_WEBUI_PORT=5000

# Enable debug mode
export LABGRID_WEBUI_DEBUG=1
```

Command-line options:

```bash
labgrid-webui --help

Options:
  --coordinator, -c   Coordinator address (default: localhost:20408)
  --port, -p          Web server port (default: 5000)
  --host              Web server host (default: 0.0.0.0)
  --debug             Enable debug mode
  --no-updates        Disable WebSocket auto-updates
```

## Example: Complete Setup

```bash
# Terminal 1: Start coordinator
labgrid-coordinator

# Terminal 2: Start exporter
cat > exporter.yaml << EOF
my-exporter:
  NetworkSerialPort:
    port: /dev/ttyUSB0
EOF
labgrid-exporter exporter.yaml

# Terminal 3: Build and start web UI
cd examples/webui-plugin
cd frontend-src && npm install && npm run build && cd ..
pip install -e .
labgrid-webui
```

Open browser to http://localhost:5000 - You're done! 🎉

## Learn More

- [Full README](README.md) - Complete documentation
- [Labgrid Docs](https://labgrid.readthedocs.io/) - Official documentation
- [Plugin Development](../../doc/plugin_development.rst) - Create your own plugins

## Need Help?

- IRC: `#labgrid` on libera.chat
- Matrix: `#labgrid:matrix.org`
- GitHub: https://github.com/labgrid-project/labgrid/issues
