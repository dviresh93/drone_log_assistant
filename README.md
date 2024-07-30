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

- Application crashes when there are no hover sections in the flight data
- Error messages need parsing; status updates required only for known logged messages
- Battery status current takes time to converge on hover, occasionally causing parser to fail the check (filtering implementation needed)

## Upcoming Features

1. Automate remaining checks
2. Implement error logging and reporting:
   - Add a button to generate reports
   - Create a map of logged messages (know errors, critical errors,etc)
3. Improve UX for displaying error timestamps more effectively