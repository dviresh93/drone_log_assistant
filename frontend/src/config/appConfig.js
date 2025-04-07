/**
 * Application configuration
 * Contains all tab definitions, their content keys, and display settings
 */

const APP_CONFIG = {
  // Main tab definitions
  mainTabs: [
    {
      id: 'healthCheck',
      label: 'Health Check',
      defaultContentKey: 'Validate FW version',
      order: 1
    },
    {
      id: 'analyze',
      label: 'Analyze',
      defaultContentKey: 'accel_spikes',
      order: 2
    }
  ],
  
  // Content categories for each tab
  contentCategories: {
    healthCheck: [
      { 
        key: 'Validate FW version', 
        displayName: 'Validate FW version',
        order: 1
      },
      { 
        key: 'Validate logged messages', 
        displayName: 'Validate logged messages',
        order: 2
      },
      { 
        key: 'IMU data check (Accel/Gyro/Mag)', 
        displayName: 'IMU data check',
        order: 3
      },
      { 
        key: 'GPS data check', 
        displayName: 'GPS data check',
        order: 4
      },
      { 
        key: 'Battery health check', 
        displayName: 'Battery health check',
        order: 5
      },
      { 
        key: 'Actuator data check', 
        displayName: 'Actuator data check',
        order: 6
      },
      { 
        key: 'Input RC data check (Manual control setpoints)', 
        displayName: 'Input RC data check',
        order: 7
      },
      { 
        key: 'Cpu & RAM usage check', 
        displayName: 'Cpu & RAM usage check',
        order: 8
      },
      { 
        key: 'Pos Vel Alt Tracking', 
        displayName: 'Pos Vel Alt Tracking',
        order: 9
      },
      { 
        key: 'EKF Innovations check', 
        displayName: 'EKF Innovations check',
        order: 10
      },
      { 
        key: 'Param Diff check', 
        displayName: 'Param Diff check',
        order: 11
      }
    ],
    analyze: [
      { 
        key: 'accel_spikes', 
        displayName: 'Motion Analysis',
        order: 1
      },
      { 
        key: 'vibration_analysis', 
        displayName: 'Vibration Analysis',
        order: 2
      },
      { 
        key: 'gps_glitches', 
        displayName: 'GPS Glitches',
        order: 3
      },
      { 
        key: 'motor_imbalance', 
        displayName: 'Motor Imbalance',
        order: 4
      },
      { 
        key: 'rc_loss', 
        displayName: 'RC Loss',
        order: 5
      }
    ]
  },
  
  // Backend key to display name mappings
  backendKeyMappings: {
    "disp_logged_messages_instance": "Validate logged messages",
    "disp_param_diff_instance": "Param Diff check",
    "disp_posvelalt_estimate_instance": "Pos Vel Alt Tracking",
    "disp_ekf_innovations_instance": "EKF Innovations check",
    "disp_sensor_status_instance": "IMU data check (Accel/Gyro/Mag)",
    "disp_gps_status_instance": "GPS data check",
    "disp_battery_status_instance": "Battery health check",
    "disp_actuator_status_instance": "Actuator data check",
    "disp_manual_control_setpoints_instance": "Input RC data check (Manual control setpoints)",
    "disp_cpu_load_instance": "Cpu & RAM usage check"
  }
};

// Helper functions to work with the configuration
export const getMainTabs = () => APP_CONFIG.mainTabs.sort((a, b) => a.order - b.order);

export const getTabById = (tabId) => 
  APP_CONFIG.mainTabs.find(tab => tab.id === tabId);

export const getContentKeysForTab = (tabId) => 
  APP_CONFIG.contentCategories[tabId]?.map(item => item.key) || [];

export const getContentCategoriesForTab = (tabId) => 
  (APP_CONFIG.contentCategories[tabId] || []).sort((a, b) => a.order - b.order);

export const getDefaultContentKeyForTab = (tabId) => {
  const tab = getTabById(tabId);
  return tab ? tab.defaultContentKey : null;
};

export const getBackendKeyMapping = (backendKey) => 
  APP_CONFIG.backendKeyMappings[backendKey] || null;

export const getDisplayNameForContentKey = (tabId, contentKey) => {
  const category = APP_CONFIG.contentCategories[tabId]?.find(item => item.key === contentKey);
  return category ? category.displayName : contentKey.replace(/_/g, ' ');
};

export default APP_CONFIG;