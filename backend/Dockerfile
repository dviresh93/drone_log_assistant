# Use an official Python runtime as a parent image
FROM python:3.9-slim

WORKDIR /app
# Copy only requirements first
COPY requirements.txt .
RUN pip3 install -r requirements.txt
# Then copy the rest of the code
COPY . .

# Make port 5000 available to the world outside this container
EXPOSE 5000

# Define environment variable
ENV FLASK_APP=ulog_api_gateway.py

# Run app.py when the container launches
CMD ["python", "ulog_api_gateway.py"]

ENV PYTHONUNBUFFERED=1

