class LoggedMessages:
    def __init__(self, base_module_class):
        self.ulog_config = base_module_class.ulog_config
        self.ulog_object = base_module_class.ulog_object
        
    def check_errors_in_logged_messages(self): 
        logged_messages = [(m.timestamp, m.log_level_str(), m.message) for m in self.ulog_object.logged_messages]
        display_logged_messages = []

        known_error_messages = self.ulog_config.get_threshold("known_error_messages")
        for i in logged_messages:
            if i[1] == "ERROR":
                # first_part_of_log_message = i[2].split(" ")[0]
                # if not any(known_error in first_part_of_log_message for known_error in known_error_messages):
                display_logged_messages.append(str(i[2]))
        
        return len(display_logged_messages) == 0, display_logged_messages # returns true or false 
    
    def process_data(self): 
        logged_messages_status_dict = {}

        logged_messages_check = None 
        logged_messages_ok = False

        logged_messages_status, logged_messages_values = self.check_errors_in_logged_messages()
        
        logged_messages_status_dict["status"] = logged_messages_status
        logged_messages_status_dict["value_status"] = logged_messages_status

        if not logged_messages_status: 
            logged_messages_status_dict["value"] ={
                "Required action" : logged_messages_values
            } 
        else: 
            logged_messages_status_dict["value"] ={
                "Required action" : "No action needed!"
            }
        print(logged_messages_status_dict)
        return logged_messages_status_dict
