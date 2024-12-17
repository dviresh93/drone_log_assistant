# Flight Data Analysis App - Docker web tool - React, Python

## To start the tool 
docker-compose up

## To stop the tool
run the bash script below, located in root folder
sudo ./docker-reset.sh 

## To build the tool 
docker-compose up --build

#### to install docker for the first time: 
sudo apt-get install docker 
sudo apt-get install docker-compose


```
## Using the Tool
This is currently getting hosted on my personal aws, to access it visit: 
http://54.86.22.182:3000/


1. Upload a ulog file. Green tabs indicate a pass, and red tabs indicate a failed check.
2. This tool generates a param diff report for every log file uploaded. 
It stores them at: ulog_parser_webapp/backend/ogs/param_diff_log
3. You tool also generates its owm log, that contains timestamps of the failed test items 
It stores them at : ulog_parser_webapp/backend/ogs/ulog_parser_app_report
4. For the checks that failed, inspect further using PlotJuggler, Suite, or [logs.px4.io](https://logs.px4.io).

## To update aws with new code, issue command: 
rsync -av -e "ssh -i vdapps.pem"     --exclude=".*/"     --exclude="*/.*/"     ulog_parser_webapp/     ec2-user@ec2-54-86-22-182.compute-1.amazonaws.com:/home/ec2-user/repo/ulog_parser_webapp

### To ssh into aws: 
ssh -i "vdapps.pem" ec2-user@ec2-54-86-22-182.compute-1.amazonaws.com

once the folder is copied over, you will need to stop existing docker container, then run the one you just 
uploaded 

to stop the existing container:
run "sudo ./docker-reset.sh"

to start the docker container: run: 
docker-compose up --build

### Constraints
- Does not process logs without any hover sections of the flight.
- Min support version for : astro: v1.5.18 altax: v1.3.6


## Todo's

### Bugs: 

### Feature requests
L3 - check for missing values, if topics are publishing at the correct rate or not 
L3 - Check and make sure none of the uorb topics stopped publishing, espcially the important ones
L3 - Simplify UX:for updating thresholds and config files to support multiple drone variants
L3 - unit tests, and git ci
L2 - Automate remaining checks.
L2 - Update documentation and usecases for how it can be used in different cases
L2 - Drone type and fw version on top of the webpage 
 
## Project Documentation
- [Project Definition (WIP)](https://docs.google.com/document/d/1pTCY0YA-20DkAHzHnJZbEh7n0wO2gGdwymcTZyWWrAE/edit?usp=sharing)
- [Project status](https://docs.google.com/spreadsheets/d/1vjbLrlLsgHv0u8WYT9we2FzjMH00Uf6mdTNBuoIc8QI/edit?gid=228814460#gid=228814460)
