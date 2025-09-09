from modules.health_check.base_health_check import BaseHealthCheck

class LoggedMessages(BaseHealthCheck):
    def get_required_topics(self):
        return []  # No topics required as we use logged_messages directly

    def __init__(self, base_module_class):
        super().__init__(base_module_class)
        self.ulog_config = base_module_class.ulog_config
        self.ulog_object = base_module_class.ulog_object
        self.process_log_review_result = base_module_class.process_log_review_result
        self.log_output = base_module_class.log_output
        
    def check_errors_in_logged_messages(self): 
        logged_messages = [(m.timestamp, m.log_level_str(), m.message) for m in self.ulog_object.logged_messages]
        display_logged_messages = []
        logged_messages_listdict = []

        known_error_messages = self.ulog_config.get_threshold("known_error_messages")
        for i in logged_messages:
            if i[1] == "ERROR":
                # first_part_of_log_message = i[2].split(" ")[0]
                # if not any(known_error in first_part_of_log_message for known_error in known_error_messages):
                display_logged_messages.append(str(i[2]))
                # Create dictionary with timestamp as key and message as value for logging
                logged_message_dict = {}
                logged_message_dict[i[0]] = str(i[2])
                logged_messages_listdict.append(logged_message_dict)
        
        return len(display_logged_messages) == 0, display_logged_messages, logged_messages_listdict # returns true or false 
    
    def _clean_error_messages(self, error_messages):
        """Clean and deduplicate error messages"""
        if not error_messages:
            return []
        
        # Clean each message: remove extra whitespace, tabs, and normalize
        cleaned_messages = []
        for msg in error_messages:
            # Remove extra whitespace, tabs, and normalize
            cleaned_msg = msg.strip().replace('\t', '').replace('  ', ' ')
            # Remove any trailing whitespace
            cleaned_msg = cleaned_msg.rstrip()
            if cleaned_msg and cleaned_msg not in cleaned_messages:
                cleaned_messages.append(cleaned_msg)
        
        return cleaned_messages
    
    def process_data(self): 
        logged_messages_status_dict = {}

        logged_messages_status, logged_messages_values, logged_messages_listdict = self.check_errors_in_logged_messages()
        print("***********************************")
        print(logged_messages_listdict)
        print("***********************************")
        
        # Log the data to app log
        log_fault_data = {}
        log_fault_data["log_logged_messages"] = logged_messages_listdict
        self.log_output.append(log_fault_data)
        
        # Log to ulg_err for file logging
        if not logged_messages_status and logged_messages_values:
            # Clean and deduplicate error messages
            cleaned_error_messages = self._clean_error_messages(logged_messages_values)
            
            if cleaned_error_messages:  # Only log if we have cleaned messages
                # Format messages for better display - join with newlines
                formatted_messages = '\n'.join(cleaned_error_messages)
                
                error_details = {
                    "status": False,
                    "value_status": False,
                    "value": {"Logged Error Messages": formatted_messages}
                }
                # Add to ulg_err for file logging
                if "Logged Messages Error" not in self.base_module_class.ulg_err:
                    self.base_module_class.ulg_err["Logged Messages Error"] = []
                self.base_module_class.ulg_err["Logged Messages Error"].append(error_details)
        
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
        return logged_messages_status_dict
