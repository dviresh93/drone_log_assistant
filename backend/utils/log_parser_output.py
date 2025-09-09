class logParserOutput:
    def __init__(*args, **kwargs):
        self.log_output_arr=[]
    
    def log_output_to_txt(self):
        for data in self.log_output: 
            with open('ulog_output.txt', 'a') as file:  # Open file in append mode
                file.write(data + '\n')  # Write data to file with a newline
                file.write("**********************************************" + '\n')  