from utils.process_log_review_results import ProcessLogReviewResult

class cpuLoadStatus:
    def __init__(self,*args,**kwargs):
        self.cpuload_dict = kwargs.get("sensor_data")
        self.vehicle_local_position = kwargs.get("vehicle_local_position")
        self.vehicle_status = kwargs.get("vehicle_status")
        self.vehicle_land_detected_dict = kwargs.get("vehicle_land_detected_dict")
        self.ulog_config = kwargs.get("ulog_config")
    
    def cpuload_check(self): 
        cpuload_listdict=[]

        for index, value in enumerate(self.cpuload_dict["load"]): 
            if value > self.ulog_config.get_threshold("cpu_load"): 
                cpuload_dict={}
                cpuload_dict[self.cpuload_dict["timestamp"][index]] = self.cpuload_dict["load"][index]
                cpuload_listdict.append(cpuload_dict)
        return cpuload_listdict
    
    def ram_health_check(self): 
        ram_usage_listdict=[]
        for index, value in enumerate(self.cpuload_dict["ram_usage"]):
            if value > self.ulog_config.get_threshold("cpu_ram_usage"):  
                ram_usage_dict={}
                ram_usage_dict[self.cpuload_dict["timestamp"][index]] = self.cpuload_dict["ram_usage"][index]
                ram_usage_listdict.append(ram_usage_dict)   
        return ram_usage_listdict
    
    def cpuload_OK(self):
        cpuload_status = {}
        cpuload_health = None
        
        process_log_review_result = ProcessLogReviewResult(ulog_config=self.ulog_config)

        cpuload_health_listdict = self.cpuload_check()
        ram_health_listdict = self.ram_health_check()

        cpuload_status.update(process_log_review_result.display_to_ui(cpuload_health_listdict, "disp_cpu_load"))
        cpuload_status.update(process_log_review_result.display_to_ui(ram_health_listdict, "disp_cpu_ram_usage"))
        cpuload_status["status"]=len(cpuload_health_listdict)==0 and len(ram_health_listdict)==0 

        return cpuload_status 