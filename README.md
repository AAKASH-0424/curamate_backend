# Curamete Backend

This is the backend server for the Curamete application, built with FastAPI and WebSockets.

## Features

- WebSocket server for real-time communication with the frontend
- REST API endpoint for medical data
- CORS configuration for local development
- Automatic periodic updates to connected clients
- Serving of all CSV data from the data folder

## Setup

1. Install Python 3.8+
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

## Running the Server

```
python main.py
```

The server will start on `http://127.0.0.1:8000`.

## API Endpoints

- `GET /` - Health check endpoint
- `GET /api/data` - Get all medical data from CSV files
- `WebSocket /ws` - WebSocket endpoint for real-time communication

## Data Structure

The backend automatically loads all CSV files from the `../data/` directory and makes them available through the WebSocket connection. The data is organized by filename (without the .csv extension) as table names.

## WebSocket Communication

The server sends the following message types:

1. `initial_data` - Sent when a client first connects with all medical data
2. `update` - Sent periodically with updated data
3. `query_response` - Response to specific queries from clients
4. `echo` - Response to messages received from clients

## Querying Data

Clients can send JSON messages with the following structure to query data:

```json
{
  "type": "query",
  "query": "search term"
}
```

The server will search all CSV data for matches and return relevant results.