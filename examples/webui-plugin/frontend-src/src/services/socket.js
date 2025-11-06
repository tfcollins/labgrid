/**
 * WebSocket client for real-time updates.
 *
 * Uses Socket.IO to receive live updates from the coordinator.
 */

import { io } from 'socket.io-client';

let socket = null;

/**
 * Connect to WebSocket server
 */
export const connectSocket = () => {
  if (socket) {
    return socket;
  }

  const SOCKET_URL = process.env.REACT_APP_SOCKET_URL || window.location.origin;

  socket = io(SOCKET_URL, {
    transports: ['websocket', 'polling'],
    reconnection: true,
    reconnectionDelay: 1000,
    reconnectionDelayMax: 5000,
    reconnectionAttempts: Infinity
  });

  socket.on('connect', () => {
    console.log('WebSocket connected');
  });

  socket.on('disconnect', () => {
    console.log('WebSocket disconnected');
  });

  socket.on('connect_error', (error) => {
    console.error('WebSocket connection error:', error);
  });

  return socket;
};

/**
 * Disconnect from WebSocket server
 */
export const disconnectSocket = () => {
  if (socket) {
    socket.disconnect();
    socket = null;
  }
};

/**
 * Request immediate update from server
 */
export const requestUpdate = () => {
  if (socket) {
    socket.emit('request_update');
  }
};
