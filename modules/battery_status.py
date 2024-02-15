class BatteryStatus: 
    def __init__(self, *args, **kwargs):
        self.ards = args
        self.kwargs = kwargs 
        self.bat0_dict = kwargs.get('bat0_data')
        self.bat1_dict = kwargs.get('bat1_data')
        self.bat_status_dict = {}
    
    def check_voltage(self, bat0_dict, bat1_dict): 
        # TODO: this needs to be handled more cleanly, check at what frequency are the battery messages published
        # use that to see if there are any missing data in battery voltage

        # what I have now is a very dumb implementation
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
            print(fault_count)
    
    def batteries_ok(self):
        # check voltage data 
        # check 5v data > 4.65
        # current at hover 30 - 50 A 
        self.bat_status_dict["both_bat_preset"] = self.check_voltage(self.bat0_dict,self.bat1_dict)
        return self.bat_status_dict

    