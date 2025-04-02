// HealthCheck tab mappings
export const HEALTHCHECK_TABS = [
  { id: 'firmware', label: 'Firmware Status' },
  { id: 'messages', label: 'Logged Messages' },
  { id: 'battery', label: 'Battery Health' },
  { id: 'gps', label: 'GPS Data' },
  { id: 'rc', label: 'RC Input' },
  { id: 'actuator', label: 'Actuator Data' },
  { id: 'imu', label: 'IMU Data' },
  { id: 'cpu', label: 'CPU & RAM' },
  { id: 'pos', label: 'Position Tracking' },
  { id: 'ekf', label: 'EKF Innovations' },
  { id: 'param', label: 'Parameter Diff' }
];

export const HEALTHCHECK_CONTENT_KEYS = {
  'firmware': 'Validate FW version',
  'messages': 'Validate logged messages',
  'battery': 'Battery health check',
  'gps': 'GPS data check',
  'rc': 'Input RC data check (Manual control setpoints)',
  'actuator': 'Actuator data check',
  'imu': 'IMU data check (Accel/Gyro/Mag)',
  'cpu': 'Cpu & RAM usage check',
  'pos': 'Pos Vel Alt Tracking',
  'ekf': 'EKF Innovations check',
  'param': 'Param Diff check'
};

// Analyze tab mappings
export const ANALYZE_TABS = [
  { id: 'motion', label: 'Motion Analysis' },
  { id: 'vibration', label: 'Vibration Analysis' },
  { id: 'gps', label: 'GPS Glitches' },
  { id: 'motor', label: 'Motor Imbalance' },
  { id: 'rc', label: 'RC Loss' }
];

export const ANALYZE_CONTENT_KEYS = {
  'motion': 'accel_spikes',
  'vibration': 'vibration_analysis',
  'gps': 'gps_glitches',
  'motor': 'motor_imbalance',
  'rc': 'rc_loss'
};

export const ANALYZE_DISPLAY_LABELS = {
  'accel_spikes': 'Motion Analysis',
  'vibration_analysis': 'Vibration Analysis',
  'gps_glitches': 'GPS Glitches',
  'motor_imbalance': 'Motor Imbalance',
  'rc_loss': 'RC Loss'
}; 