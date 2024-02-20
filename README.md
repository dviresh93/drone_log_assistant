# To run the app 

In one terminal, enter: 
npm start (this will start the user-interface)

In other terminal, enter: 
python ulog_handler.py

project definition doc (WIP):
https://docs.google.com/document/d/1pTCY0YA-20DkAHzHnJZbEh7n0wO2gGdwymcTZyWWrAE/edit?usp=sharing

trying to automate tests in: https://docs.google.com/spreadsheets/d/1WgXU_PrZwft7PrXGb5A6-wC0A0WEi-KLgqL1SpU1dvw/edit#gid=218938510

next steps: 
- validate fastforward flight timestamps logic 
- implement: actuator control, battery, gps 
- have the code read threshold and topic names in ulog form a file, and store the read values into a "Configuration Dictionary"