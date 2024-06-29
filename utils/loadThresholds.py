import yaml

class ThreshHoldValuesLog:
    def __init__(self,*args, **kwargs):
        fw_version = kwargs.get("fw_version")
        fw_map = { 
            "v1.4.0": "altax_black", 
            "v1.3.6" : "altax_black",
            "v1.5.18" : "astro_black",
            "v1.4.16" : "astro_black" 
        }

        drone_type = fw_map[fw_version]
        
        thr_file_location = f"thresholds/{drone_type}.yaml"
        # Open the file and load the YAML content
        with open(thr_file_location, 'r') as file:
            config = yaml.safe_load(file)
        
        # drone 
        self.fw_version = config['fw_version']
        self.fastfwd_flight_vel = config['fastfwd_flight_vel']
        self.hover_flight_vel = config['hover_flight_vel']
        # imu
        self.gyro_noise_hover = config['gyro_noise_hover']
        self.accel_noise_hover = config['accel_noise_hover']
        self.accel_noise_fastforward = config['accel_noise_fastforward']
        # gps
        self.gps_satellites_count_min = config['gps_satellites_count_min']
        self.gps_jamming = config['gps_jamming']
        self.gps_fix = config['gps_fix']
        self.gps_min_horizontal_accuracy = config['gps_min_horizontal_accuracy']
        # cpu
        self.ram_max_cpu_load = config['ram_max_cpu_load']
        # actuator
        self.actuator_thrust_hover = config['actuator_thrust_hover']
        
        # battery
        self.battery_count = config['battery_count']
        self.battery_current_hover = config['battery_current_hover']
        