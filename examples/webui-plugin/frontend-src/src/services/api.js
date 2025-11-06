/**
 * API client for labgrid web UI backend.
 *
 * Provides methods to interact with the Flask REST API.
 */

import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || '/api';

const api = {
  /**
   * Get all resources
   */
  async getResources(filters = {}) {
    const params = new URLSearchParams(filters);
    const response = await axios.get(`${API_BASE}/resources?${params}`);
    return response.data;
  },

  /**
   * Get specific resource details
   */
  async getResource(exporter, group, name) {
    const response = await axios.get(`${API_BASE}/resources/${exporter}/${group}/${name}`);
    return response.data;
  },

  /**
   * Get all places
   */
  async getPlaces(filters = {}) {
    const params = new URLSearchParams(filters);
    const response = await axios.get(`${API_BASE}/places?${params}`);
    return response.data;
  },

  /**
   * Get specific place details
   */
  async getPlace(placeName) {
    const response = await axios.get(`${API_BASE}/places/${placeName}`);
    return response.data;
  },

  /**
   * Acquire a place
   */
  async acquirePlace(placeName) {
    const response = await axios.post(`${API_BASE}/places/${placeName}/acquire`);
    return response.data;
  },

  /**
   * Release a place
   */
  async releasePlace(placeName) {
    const response = await axios.post(`${API_BASE}/places/${placeName}/release`);
    return response.data;
  },

  /**
   * Get all exporters
   */
  async getExporters() {
    const response = await axios.get(`${API_BASE}/exporters`);
    return response.data;
  },

  /**
   * Get specific exporter details
   */
  async getExporter(exporterName) {
    const response = await axios.get(`${API_BASE}/exporters/${exporterName}`);
    return response.data;
  },

  /**
   * Get summary statistics
   */
  async getStats() {
    const response = await axios.get(`${API_BASE}/stats`);
    return response.data;
  },

  /**
   * Health check
   */
  async healthCheck() {
    const response = await axios.get(`${API_BASE}/health`);
    return response.data;
  }
};

export default api;
