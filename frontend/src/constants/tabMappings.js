/**
 * Tab mappings - Now a thin wrapper around the central configuration
 */
import { 
  getContentKeysForTab, 
  getContentCategoriesForTab, 
  getDisplayNameForContentKey 
} from '../config/appConfig';

// Generate the content keys for backward compatibility
export const HEALTHCHECK_CONTENT_KEYS = {};
getContentCategoriesForTab('healthCheck').forEach(category => {
  HEALTHCHECK_CONTENT_KEYS[category.key] = category.key;
});

export const ANALYZE_CONTENT_KEYS = {};
getContentCategoriesForTab('analyze').forEach(category => {
  ANALYZE_CONTENT_KEYS[category.key] = category.key;
});

// Generate the display labels for backward compatibility
export const ANALYZE_DISPLAY_LABELS = {};
getContentCategoriesForTab('analyze').forEach(category => {
  ANALYZE_DISPLAY_LABELS[category.key] = category.displayName;
});

// Maintain the legacy format for tab definitions
export const HEALTHCHECK_TABS = getContentCategoriesForTab('healthCheck').map(category => ({
  id: category.key,
  label: category.displayName
}));

export const ANALYZE_TABS = getContentCategoriesForTab('analyze').map(category => ({
  id: category.key,
  label: category.displayName
}));