import os
import datetime

class LogUlgParsingResults: 
    def __init__(self, base_module_class):
        self.log_output = base_module_class.log_output
        self.drone_type =  base_module_class.ulog_config.drone_type

    def log_data_to_txt(self):
        # lgos only the fault data
        directory = "logs/ulog_parser_app_report/"
        # Create directory if it does not exist
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"Directory created: {directory}")
        else:
            print(f"Directory already exists: {directory}")
        
        current_datetime = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        file_name = directory + self.drone_type + "_" + current_datetime + ".txt"
        print(f"File will be created: {file_name}")
        # print(self.log_output)
        try:
            with open(file_name, 'a') as file:  
                for data in self.log_output: 
                    
                    file.write(str(data))
                    file.write('\n')
            print(f"File created successfully: {file_name}")
        except Exception as e:
            print(f"Error creating file: {e}")