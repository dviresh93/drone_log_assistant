# Dockerfile for frontend
FROM node:18-alpine

# Install tini (already included in alpine)
RUN apk add --no-cache tini

# Set working directory
WORKDIR /app

RUN echo "Contents of /app:" && ls -la /app

# Copy package.json and package-lock.json
COPY package*.json ./

# Install dependencies
RUN npm install
RUN npm install react-loader-spinner

# Verify that node_modules is created
RUN echo "Contents of /app/node_modules:" && ls -la /app/node_modules

# Copy the rest of the application code
COPY . .

# Verify that the application code is copied
RUN echo "Contents of /app:" && ls -la /app

# Expose the port the app runs on
EXPOSE 3000

# Start the application with proper signal handling via tini
ENTRYPOINT ["/sbin/tini", "--"]
CMD ["npm", "start"]