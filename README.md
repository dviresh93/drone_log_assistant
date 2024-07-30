# To run the app 

In one terminal, enter: 
npm start (this will start the user-interface)

In other terminal, enter: 
python ulog_handler.py

project definition doc (WIP):
https://docs.google.com/document/d/1pTCY0YA-20DkAHzHnJZbEh7n0wO2gGdwymcTZyWWrAE/edit?usp=sharing

trying to automate tests in: https://docs.google.com/spreadsheets/d/1WgXU_PrZwft7PrXGb5A6-wC0A0WEi-KLgqL1SpU1dvw/edit#gid=218938510

known bug: 
- crashes when there are no hover sections in the flight 
- need to parse the error messages, and update status for only known logged messages
- battery status current takes time to converge on hover, so sometimes the parser will fail this check, even though the data is fine (need to implement some sort of filtering)  

next immidiate feature requests: 
- automate rest of the checks 
- log errors, generate a report of some sort (a button giving an option to generate report - tells what failed when)
- improve UX for how to display error timestamps more effectively