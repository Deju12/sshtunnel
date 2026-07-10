import socket
import threading
import http.server
import socketserver
import json
import time

# Configuration
TUNNEL_PORT = 80  # Port for local client to connect
PUBLIC_PORT = 8080  # Port for internet users

# Store tunnel connections
tunnel_connections = {}

def handle_tunnel(client_socket, tunnel_id):
    """Handle tunnel from your local Windows PC"""
    print(f"✅ Local Windows PC connected! (ID: {tunnel_id})")
    tunnel_connections[tunnel_id] = client_socket
    
    # Keep connection alive
    while True:
        try:
            data = client_socket.recv(1024)
            if not data:
                break
        except:
            break
    
    print(f"❌ Local Windows PC disconnected (ID: {tunnel_id})")
    if tunnel_id in tunnel_connections:
        del tunnel_connections[tunnel_id]

def handle_public_request(public_socket):
    """Handle request from internet user"""
    try:
        # Get first available tunnel
        if not tunnel_connections:
            public_socket.send(b"HTTP/1.1 503 Service Unavailable\r\n\r\nNo tunnel active")
            public_socket.close()
            return
        
        tunnel_id = list(tunnel_connections.keys())[0]
        tunnel = tunnel_connections[tunnel_id]
        
        # Read request from internet user
        request_data = public_socket.recv(8192)
        
        # Forward to Windows PC through tunnel
        tunnel.send(request_data)
        
        # Get response from Windows PC
        response_data = tunnel.recv(8192)
        
        # Send back to internet user
        public_socket.send(response_data)
    except Exception as e:
        print(f"Error: {e}")
    finally:
        public_socket.close()

# Start tunnel listener
tunnel_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
tunnel_server.bind(('0.0.0.0', TUNNEL_PORT))
tunnel_server.listen(10)
print(f"🚀 Tunnel server running on port {TUNNEL_PORT}")

# Start public HTTP listener
public_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
public_server.bind(('0.0.0.0', PUBLIC_PORT))
public_server.listen(10)
print(f"🌐 Public server running on port {PUBLIC_PORT}")

# Main loop
tunnel_counter = 0
while True:
    try:
        # Check for new tunnel connection
        tunnel_server.settimeout(0.5)
        tunnel_socket, address = tunnel_server.accept()
        tunnel_id = f"tunnel_{tunnel_counter}"
        tunnel_counter += 1
        threading.Thread(target=handle_tunnel, args=(tunnel_socket, tunnel_id)).start()
    except:
        pass
    
    try:
        # Check for new public connection
        public_server.settimeout(0.5)
        public_socket, _ = public_server.accept()
        threading.Thread(target=handle_public_request, args=(public_socket,)).start()
    except:
        pass