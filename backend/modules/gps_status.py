class GpsStatus:
    def __init__(self, base_module_class):
        self.ulog_config = base_module_class.ulog_config
        self.is_blue = base_module_class.is_blue
        self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = base_module_class.process_log_review_result
        
        self.gps_data_dict = None
        self.vehicle_land_detected_ts = None
        if not self.is_blue:  
            self.gps_data_dict = base_module_class.ulog_dict["vehicle_gps_position"]
            self.vehicle_land_detected_ts = base_module_class.ulog_dict["vehicle_land_detected"]

        self.gps_status_dict = {}
        self.log_output=base_module_class.log_output
    
    def _check_satcount(self, gps_notlanded_indexes): 
        # sat count must be > 20 all the time 
        satcount_listdict = []
        for index in gps_notlanded_indexes:
            if self.gps_data_dict["satellites_used"][index] < self.ulog_config.get_threshold("gps_satellites_used"):
                satcount_dict={}
                satcount_dict[self.gps_data_dict["timestamp"][index]] = self.gps_data_dict["satellites_used"][index]
                satcount_listdict.append(satcount_dict)
        return satcount_listdict

    def _check_hor_acc(self, gps_notlanded_indexes):
        # check gps horizontal accuracy with and without rtk
        fault_count = 0
        hor_acc_listdict=[]
        for index in gps_notlanded_indexes: 
            if self.gps_data_dict["eph"][index] > self.ulog_config.get_threshold("gps_eph"):
                hor_acc_dict={}
                hor_acc_dict[self.gps_data_dict["timestamp"][index]] = self.gps_data_dict["eph"][index]
                hor_acc_listdict.append(hor_acc_dict)
            if self.gps_data_dict["fix_type"][index] == 6 and \
                self.gps_data_dict["eph"][index] > self.ulog_config.get_threshold("gps_eph_rtk"):
                hor_acc_dict={}
                hor_acc_dict[self.gps_data_dict["timestamp"][index]] = self.gps_data_dict["eph"][index]
                hor_acc_listdict.append(hor_acc_dict)
        return hor_acc_listdict
    
    def _check_jamming(self, gps_notlanded_indexes):
        # gps jamming should be less than 20 and no spikes above 80
        #TODO: determine spikes in this 
        # for jamming_val in jamming_arr:
        fault_count = 0
        jamming_fault_listdict = []
        for index in gps_notlanded_indexes: 
            if self.gps_data_dict["jamming_indicator"][index] > self.ulog_config.get_threshold("gps_jamming_indicator"):
                jamming_fault = {}
                jamming_fault[self.gps_data_dict["timestamp"][index]] = self.gps_data_dict["jamming_indicator"][index]
                jamming_fault_listdict.append(jamming_fault)
        
        return jamming_fault_listdict

    def _check_gps_fix(self, gps_notlanded_indexes): 
        gps_fix_err_listdict=[]
        for index in gps_notlanded_indexes: 
            tmp_dict={}
            if self.gps_data_dict["fix_type"][index]==self.ulog_config.get_threshold("gps_fix_err"): 
                tmp_dict[self.gps_data_dict["timestamp"][index]]=self.gps_data_dict["fix_type"][index]
                gps_fix_err_listdict.append(tmp_dict)
        return gps_fix_err_listdict

    def _get_gps_notlanded_indexes(self):
        vehicle_land_detected_ts = []
        gps_notlanded_indexes=[]
        for index, value in enumerate(self.vehicle_land_detected_ts["landed"]):
            if value!=1:
                vehicle_land_detected_ts.append(self.vehicle_land_detected_ts["timestamp"][index]/1000000) 
                gps_notlanded_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.gps_data_dict["timestamp"], vehicle_land_detected_ts) 
        return gps_notlanded_indexes
    
    def process_data(self): 
        print("in GPS status")
        print(self.ulog_config.drone_type, self.is_blue)
        if (self.ulog_config.drone_type == "astro" and self.is_blue): 
            pass
        else: 
            gps_status_dict={}
            

            # get closest timestamps from gps data when the vehicle is not landed  
            gps_notlanded_indexes = self._get_gps_notlanded_indexes()
            
            # check the values 
            gps_satellites_used_listdict = self._check_satcount(gps_notlanded_indexes)
            gps_eph_listdict = self._check_hor_acc(gps_notlanded_indexes)
            gps_jamming_indicator_listdict = self._check_jamming(gps_notlanded_indexes)
            gps_fix_err_listdict = self._check_gps_fix(gps_notlanded_indexes)

            log_fault_data={}
            log_fault_data["log_gps_satellites_used"]=gps_satellites_used_listdict
            log_fault_data["log_gps_eph"]=gps_eph_listdict
            log_fault_data["log_gps_jamming_indicator"]=gps_jamming_indicator_listdict
            log_fault_data["log_gps_fix"]=gps_fix_err_listdict
            self.log_output.append(log_fault_data)
            # process results to display on UIAUTOS
            gps_status_dict = {}        
            gps_status_dict = self.process_log_review_result.display_to_ui(gps_satellites_used_listdict, "disp_gps_satellites_used", gps_status_dict)
            gps_status_dict = self.process_log_review_result.display_to_ui(gps_eph_listdict, "disp_gps_eph", gps_status_dict)
            gps_status_dict = self.process_log_review_result.display_to_ui(gps_jamming_indicator_listdict, "disp_gps_jamming_indicator", gps_status_dict)
            gps_status_dict = self.process_log_review_result.display_to_ui(gps_fix_err_listdict, "disp_gps_fix", gps_status_dict)
            gps_status_dict["status"] = len(gps_satellites_used_listdict) == 0 and len(gps_eph_listdict) == 0 \
                and len(gps_jamming_indicator_listdict) == 0 and len(gps_fix_err_listdict) == 0

            if gps_status_dict: 
                return gps_status_dict