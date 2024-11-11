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
1. Upload a ulog file. Green tabs indicate a pass, and red tabs indicate a failed check.
2. This tool generates a param diff report for every log file uploaded. 
It stroes them at: ulog_parser_webapp/backend/ogs/param_diff_log
3. You tool also generates its owm log, that contains timestamps of the failed test items 
It stores them at : ulog_parser_webapp/backend/ogs/ulog_parser_app_report
4. For the checks that failed, inspect further using PlotJuggler, Suite, or [logs.px4.io](https://logs.px4.io).

### Constraits
- Does not process logs without any hover sections of the flight.
- Min support version for : astro: v1.5.18 altax: v1.3.6


## Todo's

### Bugs: 
-incorrect file names for saved log file param diff 
- check and make sure the param diff is fine 

### Feature requests
- Automate remaining checks.
- Make this whole thing asynchronous - to improve processing power
- Simplify UX:for updating thresholds and config files to support multiple drone variants 
- Update documentation and usecases for how it can be used in different cases
- check for missing values, if topics are publishing at the correct rate or not 
- Check and make sure none of the uorb topics stopped publishing, espcially the important ones
- unit tests, and git ci 
 
## Project Documentation
- [Project Definition (WIP)](https://docs.google.com/document/d/1pTCY0YA-20DkAHzHnJZbEh7n0wO2gGdwymcTZyWWrAE/edit?usp=sharing)
- [Project status](https://docs.google.com/spreadsheets/d/1vjbLrlLsgHv0u8WYT9we2FzjMH00Uf6mdTNBuoIc8QI/edit?gid=228814460#gid=228814460)
