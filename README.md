# Flight Data Analysis App - Docker web tool - React, Python

## Using the Tool
This is currently getting hosted on my personal aws, to access it visit: 
https://tinyurl.com/ulog-parser

1. Upload a ulog file. Green tabs indicate a pass, and red tabs indicate a failed/need inspection check.
2. This tool generates a param diff report for every log file uploaded, you can download this with download button 
Internally it stores them at: ulog_parser_webapp/backend/logs/param_diff_log
3. You tool also generate app log, it stores timestamps and values for the failed test in a txt file for future reference and better debugging. Timestamps are in seconds
It stores them at : ulog_parser_webapp/backend/ogs/ulog_parser_app_report
4. For the checks that failed, inspect further use PlotJuggler, for comparing timestamps with auterion suite logs, or logs.px4.io, convert timestams from seconds to minutes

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
- [Validation testing sheet](https://docs.google.com/spreadsheets/d/1vjbLrlLsgHv0u8WYT9we2FzjMH00Uf6mdTNBuoIc8QI/edit?gid=228814460#gid=228814460)
