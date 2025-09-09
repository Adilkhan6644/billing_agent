from dotenv import load_dotenv
from livekit import agents, api
from livekit.agents import AgentSession, Agent, RoomInputOptions, RunContext
from livekit.plugins import deepgram, silero, groq, rime
import os
import psycopg2
from psycopg2.extras import RealDictCursor
import asyncio
from aiohttp import web
import json
import threading
import logging

load_dotenv()

# Global variable to store the latest token ID for updating worker URL
latest_token_id = None

# Configure logging to capture LiveKit worker registration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Custom logging handler to capture worker registration URL
class WorkerURLHandler(logging.Handler):
    def emit(self, record):
        if 'registered worker' in record.getMessage() and latest_token_id:
            try:
                # Extract URL from log message
                message = record.getMessage()
                print(f"DEBUG: Full log message: {message}")  # Debug print
                
                worker_url = None
                
                # The log message contains JSON after "registered worker "
                if 'registered worker' in message:
                    # Find the JSON part of the message
                    json_start = message.find('{')
                    if json_start != -1:
                        json_str = message[json_start:]
                        try:
                            # Parse the JSON to extract the URL
                            worker_data = json.loads(json_str)
                            worker_url = worker_data.get('url')
                        except json.JSONDecodeError:
                            # Fallback to string parsing if JSON parsing fails
                            if '"url": "' in message:
                                start = message.find('"url": "') + len('"url": "')
                                end = message.find('"', start)
                                worker_url = message[start:end]
                
                if worker_url:
                    print(f"DEBUG: Extracted worker URL: {worker_url}")
                    # Update database with the actual worker URL
                    update_worker_url(latest_token_id, worker_url)
                    logger.info(f"Database updated with worker URL: {worker_url}")
                else:
                    print("DEBUG: Could not extract URL from message")
                    
            except Exception as e:
                logger.error(f"Failed to update worker URL in database: {e}")
                print(f"DEBUG: Exception details: {e}")

# Add custom handler to capture worker registration
livekit_logger = logging.getLogger('livekit.agents')
url_handler = WorkerURLHandler()
livekit_logger.addHandler(url_handler)

# Database connection
def get_db_connection():
    return psycopg2.connect("postgresql://postgres:Adilkhan69@localhost:5432/leads_db")

# Create table for storing agent tokens
def create_tokens_table():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agent_tokens (
            id SERIAL PRIMARY KEY,
            agent_name VARCHAR(255) NOT NULL,
            token TEXT NOT NULL,
            worker_url VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()

# Save token to database
def save_token_to_db(agent_name, token, worker_url=""):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO agent_tokens (agent_name, token, worker_url)
        VALUES (%s, %s, %s)
        RETURNING id
    """, (agent_name, token, worker_url))
    token_id = cursor.fetchone()[0]
    conn.commit()
    cursor.close()
    conn.close()
    return token_id

# Update worker URL in database
def update_worker_url(token_id, worker_url):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE agent_tokens 
        SET worker_url = %s 
        WHERE id = %s
    """, (worker_url, token_id))
    conn.commit()
    cursor.close()
    conn.close()

# Update worker URL by agent name
def update_worker_url_by_name(agent_name, worker_url):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE agent_tokens 
        SET worker_url = %s 
        WHERE agent_name = %s
        ORDER BY created_at DESC
        LIMIT 1
    """, (worker_url, agent_name))
    conn.commit()
    cursor.close()
    conn.close()

# --- Define your agent ---
class SimpleAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="""You are a helpful AI dental assistant. Your role is to:
            1. Greet users warmly and ask about their dental concerns
            2. Provide general dental health information and advice
            3. Help users understand common dental issues and treatments
            4. Encourage good oral hygiene practices
            5. Remind users to consult with a real dentist for serious issues
            
            Always be friendly, professional, and helpful. Start conversations by introducing yourself and asking how you can help with their dental concerns."""
        )
    
    async def on_user_speech_committed(self, user_msg: str):
        """Called when user's speech is committed"""
        print(f"User said: {user_msg}")
        return await super().on_user_speech_committed(user_msg)
    
    async def on_agent_speech_committed(self, agent_msg: str):
        """Called when agent's speech is committed"""
        print(f"Agent said: {agent_msg}")
        return await super().on_agent_speech_committed(agent_msg)

# --- Entrypoint for worker ---
async def entrypoint(ctx: agents.JobContext):
    print(f"Starting agent session for room: {ctx.room.name}")
    
    session = AgentSession(
        stt=deepgram.STT(model="nova-2", language="multi"),
        llm=groq.LLM(model="moonshotai/kimi-k2-instruct"),
        tts=deepgram.TTS(model="aura-asteria-en"),
        vad=silero.VAD.load(),
    )
    
    agent = SimpleAgent()
    
    # Start the session
    await session.start(room=ctx.room, agent=agent, room_input_options=RoomInputOptions())
    
    # Wait a moment for the room to be fully connected
    await asyncio.sleep(1)
    
    # Generate initial greeting
    print("Generating initial greeting...")
    try:
        await session.generate_reply(
            instructions="Hello! I'm your AI dental assistant. How can I help you with your dental concerns today?"
        )
        print("Initial greeting sent successfully")
    except Exception as e:
        print(f"Failed to generate initial greeting: {e}")
    
    print("Agent session started and running...")

# --- Token generation with RoomAgentDispatch ---
def create_token():
    import uuid
    # Generate a unique room name for each session
    room_name = f"dental-room-{str(uuid.uuid4())[:8]}"
    print(f"Creating token for room: {room_name}")
    
    token = api.AccessToken(
        os.getenv("LIVEKIT_API_KEY"),
        os.getenv("LIVEKIT_API_SECRET")
    ).with_identity("patient-" + str(uuid.uuid4())[:8]) \
     .with_name("Patient") \
     .with_grants(api.VideoGrants(
         room_join=True,
         room=room_name,
         can_publish=True,
         can_subscribe=True,
         can_publish_data=True
     )) \
     .with_room_config(
         api.RoomConfiguration(
             agents=[
                 api.RoomAgentDispatch(
                     agent_name="adil",     # 👈 match the worker agent name
                     metadata="dental-assistant"
                 )
             ]
         )
     )
    return token.to_jwt(), room_name

# HTTP endpoint handler to get tokens from database
async def get_tokens(request):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM agent_tokens ORDER BY created_at DESC")
        tokens = cursor.fetchall()
        cursor.close()
        conn.close()
        
        # Convert to list of dicts for JSON serialization
        token_list = []
        for token in tokens:
            token_list.append({
                'id': token['id'],
                'agent_name': token['agent_name'],
                'token': token['token'],
                'worker_url': token['worker_url'],
                'created_at': token['created_at'].isoformat() if token['created_at'] else None
            })
        
        # Create response with CORS headers
        response = web.json_response(token_list)
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        return response
    except Exception as e:
        error_response = web.json_response({'error': str(e)}, status=500)
        error_response.headers['Access-Control-Allow-Origin'] = '*'
        return error_response

# Handle OPTIONS requests for CORS
async def handle_options(request):
    response = web.Response()
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response

# Health check endpoint
async def health_check(request):
    response = web.json_response({'status': 'Server is running!', 'port': 8080})
    response.headers['Access-Control-Allow-Origin'] = '*'
    return response

# Create new token endpoint
async def create_new_token(request):
    try:
        # Generate new token
        jwt_token, room_name = create_token()
        
        # Save to database
        token_id = save_token_to_db("adil", jwt_token, "")
        
        response_data = {
            'id': token_id,
            'agent_name': 'adil',
            'token': jwt_token,
            'room_name': room_name,
            'worker_url': os.getenv("LIVEKIT_URL", "wss://demo-nlcdm8dr.livekit.cloud"),
            'created_at': None  # Will be set by database
        }
        
        print(f"Created new token for room '{room_name}' with ID: {token_id}")
        
        response = web.json_response(response_data)
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        return response
    except Exception as e:
        error_response = web.json_response({'error': str(e)}, status=500)
        error_response.headers['Access-Control-Allow-Origin'] = '*'
        return error_response

# Start HTTP server for the endpoint
async def start_http_server():
    app = web.Application()
    app.router.add_get('/tokens', get_tokens)
    app.router.add_post('/create-token', create_new_token)  # New token creation endpoint
    app.router.add_get('/health', health_check)  # Health check endpoint
    app.router.add_options('/tokens', handle_options)  # Handle CORS preflight
    app.router.add_options('/create-token', handle_options)  # Handle CORS preflight for create-token
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, 'localhost', 8080)
    await site.start()
    print("HTTP server started on http://localhost:8080")
    print("Get tokens endpoint: http://localhost:8080/tokens")
    print("Create token endpoint: http://localhost:8080/create-token")
    print("Health check endpoint: http://localhost:8080/health")
    print("Server is ready to accept requests from frontend")

if __name__ == "__main__":
    # Create table if it doesn't exist
    create_tokens_table()
    
    # Generate the JWT token with room name
    jwt_token, room_name = create_token()
    print(f"Generated Token for room '{room_name}': {jwt_token}")
    
    # Save token to database and store the ID globally
    latest_token_id = save_token_to_db("adil", jwt_token, "")
    print(f"Token saved to database with ID: {latest_token_id}")
    
    # Start HTTP server in a separate thread
    def start_server():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(start_http_server())
        loop.run_forever()
    
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # Alternative approach: Check worker URL after a delay
    def check_and_update_worker_url():
        import time
        time.sleep(5)  # Wait 5 seconds for worker to register
        try:
            # Try to get the worker URL from environment variables or LiveKit client
            from livekit.agents import WorkerOptions
            worker_options = WorkerOptions(
                entrypoint_fnc=entrypoint,
                agent_name="adil"
            )
            
            # Get LiveKit URL from environment
            livekit_url = os.getenv("LIVEKIT_URL")
            if livekit_url:
                print(f"Using LiveKit URL from environment: {livekit_url}")
                update_worker_url(latest_token_id, livekit_url)
                logger.info(f"Database updated with worker URL: {livekit_url}")
            else:
                print("No LIVEKIT_URL found in environment variables")
                
        except Exception as e:
            print(f"Failed to update worker URL via fallback method: {e}")
    
    # Start URL check in background thread
    url_check_thread = threading.Thread(target=check_and_update_worker_url, daemon=True)
    url_check_thread.start()

    # Start the agent worker - the WorkerURLHandler will capture the actual URL
    agents.cli.run_app(agents.WorkerOptions(
        entrypoint_fnc=entrypoint,
        agent_name="adil"
    ))
