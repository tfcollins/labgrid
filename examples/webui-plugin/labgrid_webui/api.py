"""
REST API endpoints for labgrid web UI.

Provides HTTP/JSON interface to coordinator functionality.
"""

import logging
from flask import Blueprint, jsonify, request
from .coordinator_client import CoordinatorClient


logger = logging.getLogger(__name__)

# Create Blueprint for API routes
api_bp = Blueprint('api', __name__, url_prefix='/api')

# Global coordinator client (initialized by server)
coordinator = None


def init_api(coordinator_client: CoordinatorClient):
    """
    Initialize API with coordinator client.

    Args:
        coordinator_client: CoordinatorClient instance
    """
    global coordinator
    coordinator = coordinator_client
    logger.info("API initialized with coordinator client")


@api_bp.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint.

    Returns:
        JSON with status and coordinator connection state
    """
    is_connected = coordinator.is_connected() if coordinator else False

    return jsonify({
        'status': 'ok' if is_connected else 'degraded',
        'coordinator_connected': is_connected,
        'version': '0.1.0'
    })


@api_bp.route('/resources', methods=['GET'])
def get_resources():
    """
    Get all resources from coordinator.

    Query parameters:
        exporter: Filter by exporter name
        cls: Filter by resource class
        available: Filter by availability (true/false)

    Returns:
        JSON with list of resources
    """
    try:
        resources = coordinator.get_resources()

        # Apply filters
        exporter_filter = request.args.get('exporter')
        cls_filter = request.args.get('cls')
        available_filter = request.args.get('available')

        if exporter_filter:
            resources = [r for r in resources if r['exporter'] == exporter_filter]

        if cls_filter:
            resources = [r for r in resources if r['cls'] == cls_filter]

        if available_filter is not None:
            is_available = available_filter.lower() == 'true'
            resources = [r for r in resources if (r['acquired'] is None) == is_available]

        return jsonify({
            'resources': resources,
            'count': len(resources)
        })

    except Exception as e:
        logger.error(f"Error getting resources: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/resources/<exporter>/<group>/<name>', methods=['GET'])
def get_resource_detail(exporter: str, group: str, name: str):
    """
    Get details of a specific resource.

    Args:
        exporter: Exporter name
        group: Resource group
        name: Resource name

    Returns:
        JSON with resource details
    """
    try:
        resources = coordinator.get_resources()

        # Find matching resource
        resource = next(
            (r for r in resources
             if r['exporter'] == exporter
             and r['group'] == group
             and r['name'] == name),
            None
        )

        if not resource:
            return jsonify({'error': 'Resource not found'}), 404

        return jsonify(resource)

    except Exception as e:
        logger.error(f"Error getting resource detail: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/places', methods=['GET'])
def get_places():
    """
    Get all places from coordinator.

    Query parameters:
        acquired: Filter by acquisition state (true/false)

    Returns:
        JSON with dictionary of places
    """
    try:
        places = coordinator.get_places()

        # Apply filters
        acquired_filter = request.args.get('acquired')

        if acquired_filter is not None:
            is_acquired = acquired_filter.lower() == 'true'
            places = {
                name: place for name, place in places.items()
                if (place['acquired'] is not None) == is_acquired
            }

        return jsonify({
            'places': places,
            'count': len(places)
        })

    except Exception as e:
        logger.error(f"Error getting places: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/places/<place_name>', methods=['GET'])
def get_place_detail(place_name: str):
    """
    Get details of a specific place.

    Args:
        place_name: Place name

    Returns:
        JSON with place details
    """
    try:
        places = coordinator.get_places()

        if place_name not in places:
            return jsonify({'error': 'Place not found'}), 404

        return jsonify(places[place_name])

    except Exception as e:
        logger.error(f"Error getting place detail: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/places/<place_name>/acquire', methods=['POST'])
def acquire_place(place_name: str):
    """
    Acquire a place.

    Args:
        place_name: Place name

    Returns:
        JSON with success status
    """
    try:
        coordinator.acquire_place(place_name)

        return jsonify({
            'success': True,
            'message': f'Place {place_name} acquired',
            'place': place_name
        })

    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error acquiring place: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/places/<place_name>/release', methods=['POST'])
def release_place(place_name: str):
    """
    Release a place.

    Args:
        place_name: Place name

    Returns:
        JSON with success status
    """
    try:
        coordinator.release_place(place_name)

        return jsonify({
            'success': True,
            'message': f'Place {place_name} released',
            'place': place_name
        })

    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error releasing place: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/exporters', methods=['GET'])
def get_exporters():
    """
    Get all exporters.

    Returns:
        JSON with dictionary of exporters
    """
    try:
        exporters = coordinator.get_exporters()

        return jsonify({
            'exporters': exporters,
            'count': len(exporters)
        })

    except Exception as e:
        logger.error(f"Error getting exporters: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/exporters/<exporter_name>', methods=['GET'])
def get_exporter_detail(exporter_name: str):
    """
    Get details of a specific exporter.

    Args:
        exporter_name: Exporter name

    Returns:
        JSON with exporter details including resources
    """
    try:
        exporters = coordinator.get_exporters()

        if exporter_name not in exporters:
            return jsonify({'error': 'Exporter not found'}), 404

        exporter = exporters[exporter_name]

        # Get resources for this exporter
        resources = coordinator.get_resources()
        exporter['resources'] = [
            r for r in resources if r['exporter'] == exporter_name
        ]

        return jsonify(exporter)

    except Exception as e:
        logger.error(f"Error getting exporter detail: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/stats', methods=['GET'])
def get_stats():
    """
    Get summary statistics.

    Returns:
        JSON with counts of resources, places, exporters
    """
    try:
        resources = coordinator.get_resources()
        places = coordinator.get_places()
        exporters = coordinator.get_exporters()

        available_resources = [r for r in resources if r['acquired'] is None]
        acquired_places = {n: p for n, p in places.items() if p['acquired']}

        return jsonify({
            'resources': {
                'total': len(resources),
                'available': len(available_resources),
                'acquired': len(resources) - len(available_resources),
            },
            'places': {
                'total': len(places),
                'acquired': len(acquired_places),
                'available': len(places) - len(acquired_places),
            },
            'exporters': {
                'total': len(exporters),
            }
        })

    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({'error': str(e)}), 500
