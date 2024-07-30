from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS

class GpsStatus:
    def __init__(self, *args, **kwargs):
        self.gps_data_dict = kwargs.get('data')
        self.vehicle_land_detected_ts = kwargs.get("vehicle_land_detected_dict")
        self.gps_status_dict = {}
        self.ulog_config = kwargs.get('ulog_config')

    def check_satcount(self, satcount_arr, gps_notlanded_indexes): 
        # sat count must be > 20 all the time 
        fault_count = 0
        for index in gps_notlanded_indexes: 
            if satcount_arr[index] < self.ulog_config.get_threshold("gps_satellites_count_min"):
                fault_count+=1
        
        if fault_count > 0: 
            return False
        else: 
            return True

    def check_hor_acc(self, hdop_arr, gps_notlanded_indexes):
        # gps horizontal accuracy < 0.5 m
        fault_count = 0
        for index in gps_notlanded_indexes: 
            if hdop_arr[index] > self.ulog_config.get_threshold("gps_min_horizontal_accuracy"):
                fault_count+=1
        
        if fault_count > 0: 
            return False
        else: 
            return True
    
    def check_jamming(self, jamming_arr, gps_notlanded_indexes):
        # gps jamming should be less than 20 and no spikes above 80
        #TODO: determine spikes in this 
        # for jamming_val in jamming_arr:
        fault_count = 0
        for index in gps_notlanded_indexes: 
            if jamming_arr[index] > self.ulog_config.get_threshold("gps_jamming")[0]:
                fault_count+=1 
        
        if fault_count > 0: 
            return False
        else: 
            return True

    def gps_ok(self): 
        gps_status_dict = {}
        vehicle_land_detected_ts = []

        for index, value in enumerate(self.vehicle_land_detected_ts["landed"]):
            if value!=1:
                vehicle_land_detected_ts.append(self.vehicle_land_detected_ts["timestamp"][index]/1000000) 
                vehicle_motion_state_ts = GetVehicleMotionStateTS()
                gps_notlanded_indexes = vehicle_motion_state_ts.find_closest_timestamps_indexes(self.gps_data_dict["timestamp"], vehicle_land_detected_ts, "gps") 
        # get timestamps of when the vehicle is not landed 

        # get closest timestamps from gps data when the vehicle is not landed  
        satcount_status = self.check_satcount(self.gps_data_dict["satellites_used"], gps_notlanded_indexes)
        hor_acc_status = self.check_hor_acc(self.gps_data_dict["eph"], gps_notlanded_indexes)
        gps_jamming_status = self.check_jamming(self.gps_data_dict["jamming_indicator"], gps_notlanded_indexes)

        if (satcount_status and hor_acc_status and gps_jamming_status):
            gps_status_dict["status"] = True
        else:
            gps_status_dict["status"] = False
        
        gps_status_dict["value_status"] = {
            "Satellite count" : satcount_status,
            "Horizontal accuracy": hor_acc_status,
            "GPS jamming": gps_jamming_status
        }
        
        gps_status_dict["value"] = {
            "Satellite count" : satcount_status,
            "Horizontal accuracy": hor_acc_status,
            "GPS jamming": gps_jamming_status
        }

        return gps_status_dict
            
