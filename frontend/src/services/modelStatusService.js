/**
 * Shared Model Status Service
 * 
 * Consolidates all model status polling to avoid redundant API calls.
 * Provides a single source of truth for model status across components.
 */

class ModelStatusService {
  constructor() {
    this.listeners = new Set();
    this.status = {
      ready: false,
      loading: true,
      error: false,
      modelInfo: null,
      lastUpdated: null
    };
    
    this.pollingInterval = null;
    this.pollingFrequency = 30000; // 30 seconds (reduced from 10s)
    this.isPolling = false;
    
    // Start polling immediately
    this.startPolling();
  }
  
  /**
   * Subscribe to status updates
   * @param {Function} callback - Called when status changes
   * @returns {Function} Unsubscribe function
   */
  subscribe(callback) {
    this.listeners.add(callback);
    
    // Immediately call with current status
    callback(this.status);
    
    // Return unsubscribe function
    return () => {
      this.listeners.delete(callback);
      
      // Stop polling if no listeners
      if (this.listeners.size === 0) {
        this.stopPolling();
      }
    };
  }
  
  /**
   * Start polling for status updates
   */
  startPolling() {
    if (this.isPolling) return;
    
    this.isPolling = true;
    console.log('[ModelStatusService] Starting status polling every', this.pollingFrequency / 1000, 'seconds');
    
    // Initial fetch
    this.fetchStatus();
    
    // Set up interval
    this.pollingInterval = setInterval(() => {
      this.fetchStatus();
    }, this.pollingFrequency);
  }
  
  /**
   * Stop polling
   */
  stopPolling() {
    if (!this.isPolling) return;
    
    this.isPolling = false;
    console.log('[ModelStatusService] Stopping status polling');
    
    if (this.pollingInterval) {
      clearInterval(this.pollingInterval);
      this.pollingInterval = null;
    }
  }
  
  /**
   * Fetch current status from API
   */
  async fetchStatus() {
    try {
      // Fetch both model status and model info in parallel
      const [statusResponse, infoResponse] = await Promise.all([
        fetch('http://localhost:5000/model_status'),
        fetch('http://localhost:5000/get_model_info')
      ]);
      
      let newStatus = { ...this.status };
      
      // Process model status
      if (statusResponse.ok) {
        const statusData = await statusResponse.json();
        newStatus = {
          ...newStatus,
          ready: statusData.status === 'ready',
          loading: statusData.status === 'loading',
          error: statusData.status === 'error',
          lastUpdated: new Date().toISOString()
        };
      }
      
      // Process model info
      if (infoResponse.ok) {
        const infoData = await infoResponse.json();
        newStatus.modelInfo = infoData;
      }
      
      // Update status and notify listeners if changed
      const hasChanged = JSON.stringify(this.status) !== JSON.stringify(newStatus);
      if (hasChanged) {
        this.status = newStatus;
        this.notifyListeners();
      }
      
      // Adjust polling frequency based on status
      this.adjustPollingFrequency();
      
    } catch (error) {
      console.error('[ModelStatusService] Error fetching status:', error);
      
      const errorStatus = {
        ...this.status,
        error: true,
        lastUpdated: new Date().toISOString()
      };
      
      if (JSON.stringify(this.status) !== JSON.stringify(errorStatus)) {
        this.status = errorStatus;
        this.notifyListeners();
      }
    }
  }
  
  /**
   * Adjust polling frequency based on current status
   */
  adjustPollingFrequency() {
    let newFrequency;
    
    if (this.status.loading) {
      // Poll more frequently when loading
      newFrequency = 10000; // 10 seconds
    } else if (this.status.ready) {
      // Poll less frequently when ready
      newFrequency = 60000; // 1 minute
    } else if (this.status.error) {
      // Poll moderately when error
      newFrequency = 30000; // 30 seconds
    } else {
      newFrequency = 30000; // Default
    }
    
    // Update frequency if changed
    if (newFrequency !== this.pollingFrequency) {
      console.log('[ModelStatusService] Adjusting polling frequency to', newFrequency / 1000, 'seconds');
      this.pollingFrequency = newFrequency;
      
      // Restart polling with new frequency
      if (this.isPolling) {
        this.stopPolling();
        this.startPolling();
      }
    }
  }
  
  /**
   * Notify all listeners of status change
   */
  notifyListeners() {
    console.log('[ModelStatusService] Status updated:', this.status);
    this.listeners.forEach(callback => {
      try {
        callback(this.status);
      } catch (error) {
        console.error('[ModelStatusService] Error calling listener:', error);
      }
    });
  }
  
  /**
   * Get current status synchronously
   */
  getCurrentStatus() {
    return { ...this.status };
  }
  
  /**
   * Force a status update
   */
  refresh() {
    console.log('[ModelStatusService] Manual refresh requested');
    this.fetchStatus();
  }
}

// Create singleton instance
const modelStatusService = new ModelStatusService();

export default modelStatusService;