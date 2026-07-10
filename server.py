import socket
import threading
import time
import os

# PRODUCTION CONFIGURATION
TUNNEL_PORT = int(os.environ.get('PORT', 4444))  # Render assigns a dynamic port
PUBLIC_PORT = 8080

# Store the tunnel connection
tunnel_connection = None

def handle_tunnel(client_socket):
    global tunnel_connection
    print(f"✅ Local client connected!")
    tunnel_connection = client_socket
    
    while True:
        try:
            data = client_socket.recv(1024)
            if not data:
                break
        except:
            break
    
    print(f"❌ Local client disconnected")
    tunnel_connection = None

def handle_public_request(public_socket):
    global tunnel_connection
    
    if not tunnel_connection:
        public_socket.send(b"HTTP/1.1 503 Service Unavailable\r\n\r\nNo tunnel active")
        public_socket.close()
        return
    
    try:
        request_data = public_socket.recv(8192)
        if not request_data:
            public_socket.close()
            return
            
        print(f"📤 Forwarding request from browser to client")
        
        # Forward to client
        tunnel_connection.send(request_data)
        
        # Get response with timeout
        tunnel_connection.settimeout(10)
        response_data = tunnel_connection.recv(8192)
        
        print(f"📥 Received response from client")
        
        # Send back to browser
        public_socket.send(response_data)
        public_socket.close()
        
    except socket.timeout:
        print("⏰ Client timeout!")
        public_socket.send(b"HTTP/1.1 504 Gateway Timeout\r\n\r\nClient timeout")
        public_socket.close()
    except Exception as e:
        print(f"❌ Error: {e}")
        public_socket.close()

# Start tunnel listener
tunnel_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
tunnel_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
tunnel_server.bind(('0.0.0.0', TUNNEL_PORT))  # Changed to 0.0.0.0 for Render
tunnel_server.listen(10)
print(f"🚀 Tunnel server running on port {TUNNEL_PORT}")

# Start public HTTP listener
public_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
public_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
public_server.bind(('0.0.0.0', PUBLIC_PORT))  # Changed to 0.0.0.0 for Render
public_server.listen(10)
print(f"🌐 Public server running on port {PUBLIC_PORT}")
print("="*50)
print("✅ PRODUCTION SERVER READY!")
print("="*50)

# Main loop
while True:
    try:
        tunnel_server.settimeout(0.5)
        tunnel_socket, _ = tunnel_server.accept()
        threading.Thread(target=handle_tunnel, args=(tunnel_socket,), daemon=True).start()
    except:
        pass
    
    try:
        public_server.settimeout(0.5)
        public_socket, _ = public_server.accept()
        threading.Thread(target=handle_public_request, args=(public_socket,), daemon=True).start()
    except:
        pass