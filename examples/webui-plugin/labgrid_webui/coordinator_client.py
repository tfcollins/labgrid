"""
Coordinator gRPC client wrapper for web UI.

This module provides a high-level interface to communicate with the labgrid
coordinator via gRPC.
"""

import logging
import grpc
from typing import Dict, List, Optional

# Import labgrid's generated gRPC code
from labgrid.remote.generated import labgrid_coordinator_pb2
from labgrid.remote.generated import labgrid_coordinator_pb2_grpc


logger = logging.getLogger(__name__)


class CoordinatorClient:
    """
    High-level client for labgrid coordinator gRPC API.

    Provides methods to query and manage resources, places, and exporters.
    """

    def __init__(self, address: str = "localhost:20408"):
        """
        Initialize coordinator client.

        Args:
            address: Coordinator address in format "host:port"
        """
        self.address = address
        self.channel = None
        self.stub = None
        self._connect()

    def _connect(self):
        """Establish gRPC channel to coordinator."""
        try:
            self.channel = grpc.insecure_channel(self.address)
            self.stub = labgrid_coordinator_pb2_grpc.CoordinatorStub(self.channel)
            logger.info(f"Connected to coordinator at {self.address}")
        except Exception as e:
            logger.error(f"Failed to connect to coordinator: {e}")
            raise

    def close(self):
        """Close gRPC channel."""
        if self.channel:
            self.channel.close()
            logger.info("Closed coordinator connection")

    def get_resources(self) -> List[Dict]:
        """
        Get list of all resources from coordinator.

        Returns:
            List of resource dictionaries with keys:
            - exporter: Exporter name
            - group: Resource group
            - cls: Resource class name
            - params: Resource parameters
            - acquired: Place that acquired this resource (or None)
        """
        try:
            request = labgrid_coordinator_pb2.GetResourcesRequest()
            response = self.stub.GetResources(request)

            resources = []
            for exporter_name, exporter_data in response.resources.items():
                for group_name, group_data in exporter_data.groups.items():
                    for res_name, res_data in group_data.resources.items():
                        resource = {
                            'exporter': exporter_name,
                            'group': group_name,
                            'name': res_name,
                            'cls': res_data.cls,
                            'params': dict(res_data.params),
                            'acquired': res_data.acquired or None,
                        }
                        resources.append(resource)

            return resources
        except grpc.RpcError as e:
            logger.error(f"gRPC error getting resources: {e}")
            raise

    def get_places(self) -> Dict[str, Dict]:
        """
        Get list of all places from coordinator.

        Returns:
            Dictionary mapping place name to place info:
            - name: Place name
            - aliases: List of aliases
            - comment: Place comment
            - matches: Resource match patterns
            - acquired: Acquisition info (user, host) or None
            - allowed: List of allowed users
            - created: Creation timestamp
            - changed: Last change timestamp
        """
        try:
            request = labgrid_coordinator_pb2.GetPlacesRequest()
            response = self.stub.GetPlaces(request)

            places = {}
            for place_name, place_data in response.places.items():
                place = {
                    'name': place_name,
                    'aliases': list(place_data.aliases),
                    'comment': place_data.comment,
                    'matches': [
                        {match.cls: dict(match.params)}
                        for match in place_data.matches
                    ],
                    'acquired': place_data.acquired or None,
                    'acquired_resources': list(place_data.acquired_resources),
                    'allowed': list(place_data.allowed),
                    'created': place_data.created,
                    'changed': place_data.changed,
                }
                places[place_name] = place

            return places
        except grpc.RpcError as e:
            logger.error(f"gRPC error getting places: {e}")
            raise

    def acquire_place(self, place_name: str) -> bool:
        """
        Acquire a place.

        Args:
            place_name: Name of place to acquire

        Returns:
            True if acquisition successful

        Raises:
            ValueError: If place doesn't exist or is already acquired
        """
        try:
            request = labgrid_coordinator_pb2.AcquirePlaceRequest(
                placename=place_name
            )
            response = self.stub.AcquirePlace(request)
            logger.info(f"Acquired place: {place_name}")
            return True
        except grpc.RpcError as e:
            logger.error(f"Failed to acquire place {place_name}: {e}")
            raise ValueError(f"Failed to acquire place: {e.details()}")

    def release_place(self, place_name: str) -> bool:
        """
        Release a place.

        Args:
            place_name: Name of place to release

        Returns:
            True if release successful

        Raises:
            ValueError: If place doesn't exist or is not acquired
        """
        try:
            request = labgrid_coordinator_pb2.ReleasePlaceRequest(
                placename=place_name
            )
            response = self.stub.ReleasePlace(request)
            logger.info(f"Released place: {place_name}")
            return True
        except grpc.RpcError as e:
            logger.error(f"Failed to release place {place_name}: {e}")
            raise ValueError(f"Failed to release place: {e.details()}")

    def get_exporters(self) -> Dict[str, Dict]:
        """
        Get list of all exporters.

        Returns:
            Dictionary mapping exporter name to exporter info:
            - name: Exporter name
            - address: Exporter network address
            - groups: List of resource groups
        """
        try:
            # Exporters are included in resources response
            request = labgrid_coordinator_pb2.GetResourcesRequest()
            response = self.stub.GetResources(request)

            exporters = {}
            for exporter_name, exporter_data in response.resources.items():
                exporters[exporter_name] = {
                    'name': exporter_name,
                    'address': exporter_data.address if hasattr(exporter_data, 'address') else 'unknown',
                    'groups': list(exporter_data.groups.keys()),
                }

            return exporters
        except grpc.RpcError as e:
            logger.error(f"gRPC error getting exporters: {e}")
            raise

    def get_coordinator_version(self) -> Optional[str]:
        """
        Get coordinator version information.

        Returns:
            Version string or None if unavailable
        """
        try:
            request = labgrid_coordinator_pb2.GetVersionRequest()
            response = self.stub.GetVersion(request)
            return response.version
        except Exception:
            return None

    def is_connected(self) -> bool:
        """
        Check if connected to coordinator.

        Returns:
            True if connection is active
        """
        try:
            # Try a simple request
            self.get_coordinator_version()
            return True
        except Exception:
            return False
