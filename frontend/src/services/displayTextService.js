// Service to handle fetching and displaying text from YAML
// Remove: import yaml from 'js-yaml'; // You'll need to install this package

// Cache for the YAML data
let displayKeyCache = null;
let isFetching = false;
let fetchPromise = null;

// Fetch the YAML file and parse it
export const fetchDisplayKeys = async () => {
  if (displayKeyCache) return displayKeyCache;
  
  // If already fetching, return the existing promise
  if (isFetching) return fetchPromise;
  
  isFetching = true;
  fetchPromise = new Promise(async (resolve) => {
    try {
      const response = await fetch('/config/ulg_app_thr/display_key_map.yaml');
      const yamlText = await response.text();
      
      // Simple YAML parser for our needs (key: value format)
      const cache = {};
      yamlText.split('\n').forEach(line => {
        // Skip comments and empty lines
        if (line.trim().startsWith('#') || !line.trim()) return;
        
        const parts = line.split(':');
        if (parts.length >= 2) {
          const key = parts[0].trim();
          const value = parts.slice(1).join(':').trim();
          cache[key] = value;
        }
      });
      
      displayKeyCache = cache;
      resolve(displayKeyCache);
    } catch (error) {
      console.error('Error loading display keys:', error);
      resolve({});
    } finally {
      isFetching = false;
    }
  });
  
  return fetchPromise;
};

// Get display text for a YAML key
export const getDisplayText = async (yamlKey) => {
  const displayKeys = await fetchDisplayKeys();
  return displayKeys[yamlKey] || yamlKey; // Fallback to the key if not found
};

// Get display text for a tab
export const getTabDisplayText = async (tabConfig) => {
  // First try to get it from YAML
  const displayText = await getDisplayText(tabConfig.yamlKey);
  
  // Fallback to the predefined label if YAML doesn't have it
  return displayText || tabConfig.label;
};

// Synchronous version - returns cached value or null
export const getDisplayTextSync = (yamlKey) => {
  if (!yamlKey) return 'Unknown';
  
  // Try to get from cache
  const displayText = displayKeyCache?.[yamlKey];
  if (displayText) return displayText;
  
  // Format key as fallback
  return yamlKey
    .replace(/^disp_/, '')
    .replace(/_instance$/, '')
    .replace(/_/g, ' ')
    .split(' ')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}; 