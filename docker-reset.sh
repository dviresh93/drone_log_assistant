#!/bin/bash

echo "Stopping all Docker containers..."
sudo docker stop $(sudo docker ps -aq) 2>/dev/null

echo "Removing all Docker containers..."
sudo docker rm $(sudo docker ps -aq) 2>/dev/null

echo "Cleaning up Docker system..."
sudo docker system prune -f

echo "Removing unused images..."
sudo docker image prune -af

echo "Removing unused volumes..."
sudo docker volume prune -f

echo "Removing unused networks..."
sudo docker network prune -f

echo "Docker cleanup complete!"