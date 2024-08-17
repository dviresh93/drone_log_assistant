# Flight Data Analysis App

## To run the application in a docker

### for ubuntu (tested on Ubuntu 22)

docker-compose up --build

#### to install docker for the first time: 
sudo apt-get install docker 
sudo apt-get install docker-compose

# Non-Docker setup instructions

## Fresh Install on a Windows Computer

### 1. Check for Python 3

To check if Python 3 is installed, open Command Prompt and enter:
```sh
python
```
If Python is installed, it will take you into the Python console. If not, it will throw an error. You can install Python from the [Windows App Store](https://www.microsoft.com/store/productId/9PJPW5LDXLZ5).

### 2. Install Node.js

Download Node.js from [here](https://nodejs.org/en/download/package-manager) and install it by clicking on the executable and accepting all permissions. After installing Python and/or Node.js, reboot or sign out and sign back in again to your computer.

### 3. Install Required Packages

In the project root folder:

- To install npm packages, run:
  ```sh
  install_npm_requirements.bat
  ```

- To install Python packages, run:
  ```sh
  install_python_requirements.bat
  ```

Reboot or sign out and sign back in again to your computer.

## Running the Application

### 1. Start the User Interface

In the project root folder, run:
```sh
start_frontend_service.bat
```

### 2. Start the Backend

In the project root folder, run:
```sh
start_backend_service.bat
```

## Using the Tool

1. Upload a ulog file. Green tabs indicate a pass, and red tabs indicate a failed check.
2. For the checks that failed, inspect further using PlotJuggler, Suite, or [logs.px4.io](https://logs.px4.io).

## Known Issues

- Improve battery current at hover checks.
- Does not process logs without any hover sections of the flight.
- Works only for Altax FW: 1.3.6, 1.4.0 and Astro FW: 1.5.8, 1.6.14.

## Upcoming Features

1. Automate remaining checks.
2. Implement error logging and reporting:
   - Add a button to generate reports.
   - Create a map of logged messages (known errors, critical errors, etc.).
3. Improve UX for displaying error timestamps more effectively.
4. Handle logs with no hover timestamps:
   - Perform and display results for checks that don't require hover timestamps.
5. Dockerize the whole thing
6. Perform a param diff 
7. Make this whole thing asynchronous - to improve processing power 

## Project Documentation
- [Project Definition (WIP)](https://docs.google.com/document/d/1pTCY0YA-20DkAHzHnJZbEh7n0wO2gGdwymcTZyWWrAE/edit?usp=sharing)
- [Project status](https://docs.google.com/spreadsheets/d/1vjbLrlLsgHv0u8WYT9we2FzjMH00Uf6mdTNBuoIc8QI/edit?gid=228814460#gid=228814460)