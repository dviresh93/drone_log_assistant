# Flight Data Analysis App

## Running the Application

1. Start the user interface:
   ```
   npm start
   ```

2. In a separate terminal, run the data handler:
   ```
   python ulog_handler.py
   ```

## Project Documentation

- [Project Definition (WIP)](https://docs.google.com/document/d/1pTCY0YA-20DkAHzHnJZbEh7n0wO2gGdwymcTZyWWrAE/edit?usp=sharing)
- [Test Automation Spreadsheet](https://docs.google.com/spreadsheets/d/1WgXU_PrZwft7PrXGb5A6-wC0A0WEi-KLgqL1SpU1dvw/edit#gid=218938510)

## Known Issues

- improve battery current at hover checks
- does not process logs without any hover sections of the flight 
- works for only altax fw: 1.3.6, 1.4.0 and astro fw: 1.5.8, 1.6.14

## Upcoming Features

1. Automate remaining checks
2. Implement error logging and reporting:
   - Add a button to generate reports
   - Create a map of logged messages (know errors, critical errors,etc)
3. Improve UX for displaying error timestamps more effectively
4. Handle logs with no hover timestamps
    - perform and display results for checks that dont require hover timestamps