# Flight Data Analysis App - Docker web tool - React, Python

## Using the Tool
This is currently getting hosted on my personal aws, to access it visit: 
https://tinyurl.com/parseulg

1. Upload a ulog file. Green tabs indicate a pass, and red tabs indicate a failed/need inspection check.
2. FAILED checks: For the checks that failed, click on the tab with errors, it will expand and show the faile values with timestamps in milliseconds. To inspect further use PlotJuggler, for comparing timestamps with auterion suite logs, or logs.px4.io, convert timestams from seconds to minutes
3. Param Diff:  For every log file uploaded, you can download this with download button 
Internally it stores them at: ulog_parser_webapp/backend/logs/param_diff_log
4. App log: Stores timestamps and values for the failed test in a txt file for future reference and better debugging. Timestamps are in seconds
It stores them at : ulog_parser_webapp/backend/ogs/ulog_parser_app_report

## PASS/FAIL: CRITERIA/GUIDE: 
For astro FAIL if: 
 - Any of these topcis are RED: Actuator data, IMU data check, cpu & ram usage check, pos vel alt tracking, ekf innovations check, Input RC check, Validate FW Check 
 - If Battery health check is red, then click on it, if battery current check at hover is just out for range (12, 18) like say 20, it will be marked as red, and total number of those errors is < 10, then >this check can be passed, since its only slightly out of range, and not too many errors, else FAIL. All the other checks must be green, else FAIL.  

### Constraints
- Min support version for : astro: v1.5.18 altax: v1.3.6

## Dev instructions: 

### To start the tool 
docker-compose up

### To stop the tool
run the bash script below, located in root folder
sudo ./docker-reset.sh 

### To build the tool 
docker-compose up --build

### To ssh into aws: 
ssh -i "vdapps.pem" ec2-user@ec2-54-86-22-182.compute-1.amazonaws.com

### To update aws with new code, issue command: 
rsync -av -e "ssh -i vdapps.pem"     --exclude=".*/"     --exclude="*/.*/"     ulog_parser_webapp/     ec2-user@ec2-54-86-22-182.compute-1.amazonaws.com:/home/ec2-user/repo/ulog_parser_webapp

once the folder is copied over, you will need to stop existing docker container, then run the one you just 
uploaded 

#### to install docker for the first time: 
sudo apt-get install docker 
sudo apt-get install docker-compose

## Project Documentation
- [Project Todo's/roadmap/braindump](https://docs.google.com/document/d/1pTCY0YA-20DkAHzHnJZbEh7n0wO2gGdwymcTZyWWrAE/edit?usp=sharing)
- [Ulog Tool validation tests](https://docs.google.com/spreadsheets/d/1oZUmYCKCToLg70_41R3RHUoC49IVkhnvc-n9-GA6IIc/edit?gid=1290340434#gid=1290340434)
- [Individual tests sheet](https://docs.google.com/spreadsheets/d/1vjbLrlLsgHv0u8WYT9we2FzjMH00Uf6mdTNBuoIc8QI/edit?gid=228814460#gid=228814460)
