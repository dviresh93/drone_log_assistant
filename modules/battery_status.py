class BatteryStatus: 
    def __init__(self, *args, **kwargs):
        self.ards = args
        self.kwargs = kwargs 
        self.bat0_dict = kwargs.get('bat0_data')
        self.bat1_dict = kwargs.get('bat1_data')
        self.hover_ts_arr = kwargs.get('hover_ts')
        self.bat_status_dict = {}
    
    def check_voltage(self, bat0_dict, bat1_dict): 
        fault_count = [0,0]
        for volt in self.bat0_dict['voltage_v']: 
            if volt == 0: 
                fault_count += 1
        for volt in self.bat1_dict['voltage_v']: 
            if volt == 0: 
                fault_count += 1

        for count in fault_count: 
            if count > 0:
                return False

        return True
    
    def check_current(self, bat0_dict, bat1_dict): 
        fault_count = [0,0]
        for current in self.bat0_dict['current_a']: 
            if current == 0: 
                fault_count[0] += 1
        for current in self.bat1_dict['current_a']: 
            if current == 0: 
                fault_count[1] += 1

        for count in fault_count: 
            # this will always fail because current sensor is not present on both the battery
            # TODO find a better way to handle this case
            if count > 0:
                return False

        return True
    
    def check_soc(self, bat0_dict, bat1_dict): 
        fault_count = [0,0]
        for soc in self.bat0_dict['remaining']: 
            if soc == 0: 
                fault_count[0] += 1
        for soc in self.bat1_dict['remaining']: 
            if soc == 0: 
                fault_count[1] += 1

        for count in fault_count: 
            if count > 0:
                return False

        return True

    def check_current_at_hover(self, bat0_dict, bat1_dict): 
        # I am going to keep it this way because only of the battery have current sensosr on them
        # so with this, I am checking if any of the battery is good, I say true, else false
        # TODO need to a comeup with a better implementation for this
        bat0_fault_count = 0
        bat1_fault_count = 0

        bat0_current_hover = [self.bat0_dict["current_a"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        bat1_current_hover = [self.bat1_dict["current_a"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        
        for current in bat0_current_hover: 
            if current > 30 and current < 50: 
                bat0_fault_count += 1
        for current in bat1_current_hover: 
            if current > 30 and current < 50: 
                bat1_fault_count += 1
    
        if bat0_fault_count == 0 or  bat1_fault_count == 0:
            return True
        else: 
            return False

    def check_5v(self, bat0_dict, bat1_dict): 
        # TODO: still need to implement this, need to check how is this done in auterion suite
        fault_count = 0
        for volt in self.bat0_dict['voltage_v']: 
            if volt == 0: 
                fault_count += 1
        for volt in self.bat1_dict['voltage_v']: 
            if volt == 0: 
                fault_count += 1

        if fault_count ==0:
            return True
        else: 
            return False

    def batteries_ok(self):
        # check voltage data 
        # check 5v data > 4.65
        # current at hover 30 - 50 A

        for keys in self.bat0_dict.keys(): 
            print(keys)
        self.bat_status_dict["both_battery_voltages_present"] = self.check_voltage(self.bat0_dict,self.bat1_dict)
        self.bat_status_dict["both_battery_current_present"] = self.check_current(self.bat0_dict,self.bat1_dict)
        self.bat_status_dict["both_battery_soc_present"] = self.check_soc(self.bat0_dict,self.bat1_dict)
        
        self.bat_status_dict["both_battery_current_at_hover_OK"] = self.check_current_at_hover(self.bat0_dict,self.bat1_dict)

        #TODO: need to understand how is this computed in auterion suite
        # self.bat_status_dict["both_battery_5v_greater_than_4.65"] = self.check_5v(self.bat0_dict,self.bat1_dict)

        return self.bat_status_dict

    