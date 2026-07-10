import asyncio
import websockets
import socket
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading

# --- CONFIGURATION ---
PORT = 10000  # Render assigns this automatically via environment
LOCAL_PORT = 3000

# --- 1. RENDER HEALTH CHECK HANDLER ---
# This runs on the SAME port and answers Render's "HEAD /" checks
class HealthHandler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()
    
    def do_GET(self):
        # Optional: show a simple message in browser
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(b"<h1>Render Tunnel is running!</h1><p>WebSocket server is active.</p>")
    
    def log_message(self, format, *args):
        # Suppress verbose logs
        pass

def run_health_server():
    server_address = ('0.0.0.0', PORT)
    httpd = HTTPServer(server_address, HealthHandler)
    print(f"✅ HTTP Health Check Server running on port {PORT}")
    httpd.serve_forever()

# --- 2. WEBSOCKET TUNNEL HANDLER ---
async def websocket_handler(websocket, path):
    print("✅ Local client connected via WebSocket!")
    try:
        async for message in websocket:
            print("📤 Forwarding request to local website...")
            try:
                local = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                local.settimeout(5)
                local.connect(('127.0.0.1', LOCAL_PORT))
                local.send(message)
                
                response = b''
                while True:
                    chunk = local.recv(4096)
                    if not chunk:
                        break
                    response += chunk
                local.close()
                
                await websocket.send(response)
                print("📥 Sent response back")
            except Exception as e:
                print(f"⚠️ Error: {e}")
                await websocket.send(b"HTTP/1.1 502 Bad Gateway\r\n\r\nError")
    except websockets.exceptions.ConnectionClosed:
        print("❌ Client disconnected")

async def main():
    # Start the HTTP health check server in a separate thread
    health_thread = threading.Thread(target=run_health_server, daemon=True)
    health_thread.start()
    
    # Start the WebSocket server on a SUB-port (Render allows multiple ports)
    WS_PORT = 8080  
    async with websockets.serve(websocket_handler, "0.0.0.0", WS_PORT):
        print(f"🚀 WebSocket Tunnel running on port {WS_PORT}")
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())