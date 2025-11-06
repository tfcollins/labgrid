"""
Flask web server for labgrid web UI.

Main entry point for the web UI application. Serves REST API and React frontend.
"""

import os
import sys
import logging
import argparse
from pathlib import Path

from flask import Flask, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO

from .coordinator_client import CoordinatorClient
from .api import api_bp, init_api


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Flask app and SocketIO
app = Flask(__name__)
app.config['SECRET_KEY'] = os.urandom(24)
socketio = SocketIO(app, cors_allowed_origins="*")

# Coordinator client
coordinator = None


def create_app(coordinator_address: str = "localhost:20408", debug: bool = False):
    """
    Create and configure Flask application.

    Args:
        coordinator_address: Address of labgrid coordinator
        debug: Enable debug mode

    Returns:
        Configured Flask app
    """
    global coordinator

    # Configure CORS for development
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Initialize coordinator client
    try:
        coordinator = CoordinatorClient(coordinator_address)
        logger.info(f"Connected to coordinator at {coordinator_address}")
    except Exception as e:
        logger.error(f"Failed to connect to coordinator: {e}")
        logger.error("Web UI will start but API calls will fail")
        # Continue anyway - app can still serve frontend

    # Initialize API with coordinator client
    init_api(coordinator)

    # Register API blueprint
    app.register_blueprint(api_bp)

    # Frontend routes
    frontend_dir = Path(__file__).parent / 'frontend'

    @app.route('/')
    def index():
        """Serve React app index."""
        if not frontend_dir.exists():
            return (
                "Frontend not built. "
                "Run 'npm run build' in frontend-src/ directory. "
                "See README.md for instructions."
            ), 503

        return send_from_directory(str(frontend_dir), 'index.html')

    @app.route('/<path:path>')
    def serve_static(path):
        """Serve static files (JS, CSS, images)."""
        file_path = frontend_dir / path
        if file_path.exists() and file_path.is_file():
            return send_from_directory(str(frontend_dir), path)
        # Fallback to index for client-side routing
        return send_from_directory(str(frontend_dir), 'index.html')

    # WebSocket events
    @socketio.on('connect')
    def handle_connect():
        """Handle client WebSocket connection."""
        logger.info('WebSocket client connected')

    @socketio.on('disconnect')
    def handle_disconnect():
        """Handle client WebSocket disconnection."""
        logger.info('WebSocket client disconnected')

    @socketio.on('request_update')
    def handle_request_update():
        """Handle client request for data update."""
        logger.debug('Client requested update')
        emit_coordinator_update()

    return app


def emit_coordinator_update():
    """
    Fetch current state from coordinator and emit to clients.

    This is called periodically to push updates to connected clients.
    """
    try:
        if coordinator:
            resources = coordinator.get_resources()
            places = coordinator.get_places()
            exporters = coordinator.get_exporters()

            socketio.emit('resources_update', {'resources': resources})
            socketio.emit('places_update', {'places': places})
            socketio.emit('exporters_update', {'exporters': exporters})

    except Exception as e:
        logger.error(f"Error emitting update: {e}")
        socketio.emit('error', {'message': str(e)})


def start_update_thread():
    """
    Start background thread for periodic updates.

    Sends coordinator state updates to connected clients every 5 seconds.
    """
    import threading
    import time

    def update_loop():
        while True:
            time.sleep(5)  # Update every 5 seconds
            try:
                emit_coordinator_update()
            except Exception as e:
                logger.error(f"Error in update loop: {e}")

    thread = threading.Thread(target=update_loop, daemon=True)
    thread.start()
    logger.info("Started background update thread")


def main():
    """
    Main entry point for labgrid-webui command.

    Parses command-line arguments and starts web server.
    """
    parser = argparse.ArgumentParser(
        description='Labgrid Web UI - React-based interface for labgrid coordinator'
    )
    parser.add_argument(
        '--coordinator', '-c',
        default=os.environ.get('LABGRID_COORDINATOR', 'localhost:20408'),
        help='Coordinator address (default: localhost:20408 or $LABGRID_COORDINATOR)'
    )
    parser.add_argument(
        '--port', '-p',
        type=int,
        default=int(os.environ.get('LABGRID_WEBUI_PORT', '5000')),
        help='Web server port (default: 5000 or $LABGRID_WEBUI_PORT)'
    )
    parser.add_argument(
        '--host',
        default='0.0.0.0',
        help='Web server host (default: 0.0.0.0)'
    )
    parser.add_argument(
        '--debug',
        action='store_true',
        default=os.environ.get('LABGRID_WEBUI_DEBUG', '').lower() in ('1', 'true', 'yes'),
        help='Enable debug mode'
    )
    parser.add_argument(
        '--no-updates',
        action='store_true',
        help='Disable automatic WebSocket updates'
    )

    args = parser.parse_args()

    # Set debug logging
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Debug mode enabled")

    # Create Flask app
    logger.info(f"Starting Labgrid Web UI on {args.host}:{args.port}")
    logger.info(f"Connecting to coordinator at {args.coordinator}")

    create_app(coordinator_address=args.coordinator, debug=args.debug)

    # Start background update thread
    if not args.no_updates:
        start_update_thread()

    # Start server
    try:
        socketio.run(
            app,
            host=args.host,
            port=args.port,
            debug=args.debug,
            use_reloader=args.debug  # Only reload in debug mode
        )
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        if coordinator:
            coordinator.close()
        sys.exit(0)
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
