import os
import glob
import csv
import json
import asyncio
import threading
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

app = FastAPI()

# Allow frontend origin (adjust port if Vite uses another)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

connected_clients = set()

class CSVReloadHandler(FileSystemEventHandler):
    """Handler for monitoring CSV file changes"""
    
    def __init__(self, callback):
        self.callback = callback
        
    def on_modified(self, event):
        if event.is_directory:
            return
        if event.src_path.endswith('.csv'):
            print(f"CSV file changed: {event.src_path}")
            # Run the callback in a separate thread to avoid blocking
            thread = threading.Thread(target=self._run_callback)
            thread.daemon = True
            thread.start()
    
    def _run_callback(self):
        """Run the callback function"""
        # Create a new event loop for this thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self.callback())
        finally:
            loop.close()

def load_all_csv_data():
    """
    Load CSV files from the `data` folder inside backend folder.
    Each csv becomes a table keyed by filename without extension.
    """
    data = {}
    # data dir is relative to this script's folder
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    if os.path.exists(data_dir):
        csv_files = glob.glob(os.path.join(data_dir, "*.csv"))
        for file_path in csv_files:
            filename = os.path.basename(file_path)
            table_name = os.path.splitext(filename)[0]
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    csv_reader = csv.DictReader(file)
                    rows = list(csv_reader)
                    data[table_name] = rows
                    print(f"Loaded {len(rows)} rows from {filename}")
                    # Print first row to debug structure
                    if rows:
                        print(f"First row of {filename}: {rows[0]}")
            except Exception as e:
                print(f"Error reading {file_path}: {e}")
    else:
        print(f"Data directory not found: {data_dir}")
    return data

# load on startup
all_csv_data = load_all_csv_data()

# Set up file watcher for automatic reloading
def setup_file_watcher():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    if os.path.exists(data_dir):
        event_handler = CSVReloadHandler(reload_csv_data)
        observer = Observer()
        observer.schedule(event_handler, data_dir, recursive=False)
        observer.start()
        print(f"File watcher started for {data_dir}")
        return observer
    return None

async def reload_csv_data():
    """Reload all CSV data and notify connected clients"""
    global all_csv_data
    print("Reloading CSV data...")
    all_csv_data = load_all_csv_data()
    
    # Notify all connected clients about the update
    if connected_clients:
        update_message = {
            "type": "data_update",
            "data": all_csv_data,
            "timestamp": asyncio.get_event_loop().time()
        }
        disconnected = set()
        for client in connected_clients:
            try:
                await client.send_text(json.dumps(update_message))
            except WebSocketDisconnect:
                disconnected.add(client)
        # Remove disconnected clients
        for client in disconnected:
            connected_clients.discard(client)
        print(f"Notified {len(connected_clients)} clients about data update")

# Set up file watcher on startup
file_observer = None

@app.on_event("startup")
async def startup_event():
    global file_observer
    file_observer = setup_file_watcher()

@app.on_event("shutdown")
def shutdown_event():
    global file_observer
    if file_observer:
        file_observer.stop()
        file_observer.join()

@app.get("/")
async def root():
    return {"message": "Curamete Backend API"}

@app.get("/api/data")
async def get_all_data():
    return {"data": all_csv_data}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint that greets the client, sends initial CSV data,
       and processes incoming queries."""
    print("WebSocket connection attempt")
    await websocket.accept()
    print("WebSocket connection accepted")
    connected_clients.add(websocket)

    try:
        # 1) Greet immediately
        greeting = {
            "type": "greeting",
            "message": "Hi! 👋 I'm Curamete — your medical assistant. Tell me about your symptoms and I'll ask you some follow-up questions to better understand your condition. For example, you can say 'I have a fever' or 'I have a headache'."
        }
        await websocket.send_text(json.dumps(greeting))
        print("Greeting sent")

        # 2) Send initial CSV data (optional for client)
        initial_data = {"type": "initial_data", "data": all_csv_data}
        await websocket.send_text(json.dumps(initial_data))
        print("Initial data sent")

        # 3) Main loop - wait for messages
        while True:
            text = await websocket.receive_text()
            print(f"Received message from client: {text}")

            # Try parse JSON; fall back to plain text as query
            try:
                payload = json.loads(text)
            except json.JSONDecodeError:
                payload = {"type": "query", "query": text}

            # Ensure payload is a dictionary
            if not isinstance(payload, dict):
                payload = {"type": "query", "query": str(payload)}

            # Extract chat ID if present
            chat_id = payload.get("chatId") if isinstance(payload, dict) else None
            
            if payload.get("type") == "init":
                # Handle initialization message with chat ID
                print(f"Initialized chat session: {chat_id}")
                # We could store chat session info here if needed
            elif payload.get("type") == "query":
                raw_query = payload.get("query", "")
                user = payload.get("user", "anonymous")
                response_data = process_query(raw_query, all_csv_data)
                # Include all CSV data in the response for frontend reference
                response_data["all_csv_data"] = all_csv_data
                query_response = {
                    "type": "query_response",
                    "query": raw_query,
                    "data": response_data,
                    "chatId": chat_id,
                    "user": user
                }
                await websocket.send_text(json.dumps(query_response))
                print(f"Sent query response for chat {chat_id}")
            else:
                # generic ack/echo
                resp = {
                    "type": "ack",
                    "message": "Server received your message.",
                    "received": payload,
                    "chatId": chat_id
                }
                await websocket.send_text(json.dumps(resp))

    except WebSocketDisconnect:
        print("WebSocket disconnected")
        if websocket in connected_clients:
            connected_clients.remove(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        if websocket in connected_clients:
            connected_clients.remove(websocket)

# Store active chat sessions
active_sessions = {}

def process_query(query, data):
    """
    Process a query and return relevant information.
    Handles both direct disease queries and conversational flow.
    """
    if not query:
        return {"message": "Please tell me your symptom or problem (e.g., 'headache', 'fever', 'chest pain')."}

    q = str(query).strip().lower()
    query_words = [w for w in q.split() if w]

    # Dynamically detect symptom keywords from followups CSV
    symptom_keywords = []
    if "followups" in data:
        for row in data["followups"]:
            symptom_key = row.get("symptom_key", "")
            if symptom_key and symptom_key not in symptom_keywords:
                symptom_keywords.append(symptom_key)
    
    # If no followups data, use default keywords
    if not symptom_keywords:
        symptom_keywords = [
            "fever", "headache", "stomach pain", "nausea", "vomiting", 
            "cough", "sore throat", "runny nose", "fatigue", "shortness of breath",
            "chest pain", "dizziness", "back pain", "joint pain", "muscle pain",
            "joint stiffness", "itchy skin", "seizures", "confusion", "cold"
        ]
    
    detected_symptom = None
    
    # More sophisticated symptom detection
    for symptom in symptom_keywords:
        if symptom in q:
            detected_symptom = symptom
            break
    
    # If no exact match, try partial matching
    if not detected_symptom:
        for symptom in symptom_keywords:
            # Check if any word in the symptom is in the query
            symptom_words = symptom.split()
            if any(word in q for word in symptom_words):
                detected_symptom = symptom
                break
    
    results = {}
    
    # If we detect a symptom that has follow-ups, provide those questions
    if detected_symptom:
        # Special handling for "cold" - map to runny nose or sore throat
        if detected_symptom == "cold":
            # Check if user is talking about symptoms of a cold
            if "runny" in q or "nose" in q:
                detected_symptom = "runny nose"
            elif "sore" in q or "throat" in q:
                detected_symptom = "sore throat"
            elif "cough" in q:
                detected_symptom = "cough"
            else:
                # Default to runny nose for general cold symptoms
                detected_symptom = "runny nose"
        
        followup_questions = get_followup_questions(detected_symptom, data)
        if followup_questions:
            results["followups"] = followup_questions
            # Add decision rules for context
            decision_rules = get_relevant_decision_rules(detected_symptom, data)
            if decision_rules:
                results["decision_rules"] = decision_rules
            return results
    
    # Check for direct disease matches
    disease_matches = search_diseases(q, query_words, data)
    if disease_matches:
        results["diseases"] = disease_matches
        return results
    
    # Try general search
    general_matches = search_all_data(q, query_words, data)
    if general_matches:
        results.update(general_matches)
        return results

    return {"message": "No matches found for your query. Try describing your symptoms like 'fever', 'headache', or 'stomach pain' and I'll ask you follow-up questions to help understand your condition."}

def search_diseases(query, query_words, data):
    """Search for direct disease matches"""
    if "diseases" not in data:
        return []
        
    matches = []
    for row in data["diseases"]:
        # Check all fields in the row for matches
        row_match = False
        for key, value in row.items():
            if value and query in str(value).lower():
                row_match = True
                break
            # Check for multiple query words
            elif query_words and all(word in str(value).lower() for word in query_words):
                row_match = True
                break
        
        if row_match:
            matches.append(row)
    
    return matches[:5]  # Return up to 5 matches

def get_followup_questions(query, data):
    """Get follow-up questions based on the initial symptom"""
    if "followups" not in data:
        return []
        
    matches = []
    for row in data["followups"]:
        # Check if the symptom key matches the query
        symptom_key = row.get("symptom_key", "")
        if symptom_key and query in symptom_key.lower():
            matches.append(row)
        # Also check for partial matches
        elif symptom_key and any(word in symptom_key.lower() for word in query.split()):
            matches.append(row)
    
    # Sort by question order if available
    if matches and "q_order" in matches[0]:
        try:
            matches.sort(key=lambda x: int(x.get("q_order", 0)))
        except:
            pass  # If sorting fails, keep original order
    
    # Return first 10 questions for more detailed assessment, but prioritize key questions
    if len(matches) > 10:
        # Prioritize questions that are most diagnostic
        key_questions = [q for q in matches if int(q.get("q_order", 0)) <= 5]
        if len(key_questions) >= 5:
            return key_questions[:5]  # Return top 5 key questions
        else:
            return matches[:10]  # Return first 10 if not enough key questions
    return matches

def get_relevant_decision_rules(query, data):
    """Get decision rules related to the query"""
    if "decision_rules" not in data:
        return []
        
    matches = []
    for row in data["decision_rules"]:
        # Check all fields in the row for matches
        row_match = False
        for key, value in row.items():
            if value and query in str(value).lower():
                row_match = True
                break
        
        if row_match:
            matches.append(row)
    
    return matches[:5]

def search_all_data(query, query_words, data):
    """Search across all data tables"""
    results = {}
    
    for table_name, rows in data.items():
        matches = []
        for row in rows:
            row_match = False
            for key, value in row.items():
                # Skip None keys which can occur with malformed CSV data
                if key is None:
                    continue
                    
                if value is None:
                    continue
                    
                if isinstance(value, (list, tuple)):
                    value_str = " ".join(map(str, value))
                elif isinstance(value, dict):
                    value_str = " ".join(f"{k} {v}" for k, v in value.items())
                else:
                    value_str = str(value)

                value_lower = value_str.lower()
                for word in query_words:
                    if word in value_lower:
                        row_match = True
                        break
                if row_match:
                    break

            if row_match:
                matches.append(row)

        if matches:
            results[table_name] = matches[:3]

    return results

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)