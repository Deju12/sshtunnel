import asyncio
import websockets
import socket
import os

# Render assigns this port automatically
PORT = int(os.environ.get('PORT', 10000))
LOCAL_PORT = 3000

async def handler(websocket):
    print("✅ Local client connected via WebSocket!")
    try:
        async for message in websocket:
            print("📤 Forwarding request to local website...")
            try:
                # Connect to local website
                local = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                local.settimeout(5)
                local.connect(('127.0.0.1', LOCAL_PORT))
                local.send(message)
                
                # Read response
                response = b''
                while True:
                    chunk = local.recv(4096)
                    if not chunk:
                        break
                    response += chunk
                local.close()
                
                # Send response back
                await websocket.send(response)
                print("📥 Sent response back")
            except Exception as e:
                print(f"⚠️ Error: {e}")
                await websocket.send(b"HTTP/1.1 502 Bad Gateway\r\n\r\nError")
    except websockets.exceptions.ConnectionClosed:
        print("❌ Client disconnected")

async def main():
    # Start the WebSocket server
    async with websockets.serve(handler, "0.0.0.0", PORT):
        print(f"🚀 WebSocket Tunnel running on port {PORT}")
        print("✅ Your code is LIVE on Render!")
        await asyncio.Future()

# THIS IS THE MAGIC LINE: It tells Render "I am an HTTP server" 
# so it stops sending HEAD requests to your WebSocket port
if __name__ == "__main__":
    # Create a dummy HTTP endpoint that answers Render's health checks
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import threading
    
    class HealthHandler(BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.send_response(200)
            self.end_headers()
        def do_GET(self):
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b"<h1>WebSocket Tunnel is running</h1>")
    
    # Run the HTTP health server on a DIFFERENT port (8080) so it doesn't conflict
    def run_health_server():
        httpd = HTTPServer(('0.0.0.0', 8080), HealthHandler)
        print(f"✅ Health check server running on port 8080")
        httpd.serve_forever()
    
    # Start health server in background
    health_thread = threading.Thread(target=run_health_server, daemon=True)
    health_thread.start()
    
    # Start WebSocket server in main thread
    asyncio.run(main())