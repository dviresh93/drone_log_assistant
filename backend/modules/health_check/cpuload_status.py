from modules.health_check.base_health_check import BaseHealthCheck

class CpuLoadStatus(BaseHealthCheck):
    def get_required_topics(self):
        return [
            "cpuload",
            "logger_status"
        ]

    def __init__(self, base_module_class):
        super().__init__(base_module_class)
        self.ulog_config = base_module_class.ulog_config
        self.process_log_review_result = base_module_class.process_log_review_result
        self.log_output = base_module_class.log_output
        self.hover_ts = base_module_class.hover_ts

        if not self.validation_result:
            self.cpuload = self.topic_data["cpuload"]
            self.logger_status = self.topic_data["logger_status"]

    def _cpuload_check(self): 
        cpuload_listdict=[]

        for index, value in enumerate(self.cpuload["load"]): 
            if value > self.ulog_config.get_threshold("cpu_load"): 
                cpuload_dict={}
                cpuload_dict[self.cpuload["timestamp"][index]] = self.cpuload["load"][index]
                cpuload_listdict.append(cpuload_dict)
        return cpuload_listdict
    
    def _ram_health_check(self): 
        ram_usage_listdict=[]
        for index, value in enumerate(self.cpuload["ram_usage"]):
            if value > self.ulog_config.get_threshold("cpu_ram_usage"):  
                ram_usage_dict={}
                ram_usage_dict[self.cpuload["timestamp"][index]] = self.cpuload["ram_usage"][index]
                ram_usage_listdict.append(ram_usage_dict)   
        return ram_usage_listdict
    
    def process_data(self):
        cpuload_status = {}
        cpuload_health = None
        
        cpuload_health_listdict = self._cpuload_check()
        ram_health_listdict = self._ram_health_check()

        log_fault_data={}
        log_fault_data['log_cpu_load']=cpuload_health_listdict
        log_fault_data["log_cpu_ram_usage"]=ram_health_listdict
        self.log_output.append(log_fault_data)

        # display on UI
        cpuload_status = self.process_log_review_result.display_to_ui(cpuload_health_listdict, "disp_cpu_load",cpuload_status)
        cpuload_status = self.process_log_review_result.display_to_ui(ram_health_listdict, "disp_cpu_ram_usage", cpuload_status)
        cpuload_status["status"]=len(cpuload_health_listdict)==0 and len(ram_health_listdict)==0 

        return cpuload_status 