import socket
import threading
import time

TUNNEL_PORT = 8080
PUBLIC_PORT = 8080

tunnel_connection = None
tunnel_id_counter = 0

def handle_tunnel(client_socket):
    global tunnel_connection
    tunnel_id = tunnel_id_counter
    print(f"✅ Local client connected! (ID: {tunnel_id})")
    tunnel_connection = client_socket
    
    # Keep connection alive
    while True:
        try:
            data = client_socket.recv(1024)
            if not data:
                break
        except:
            break
    
    print(f"❌ Local client disconnected (ID: {tunnel_id})")
    tunnel_connection = None

def handle_public_request(public_socket):
    global tunnel_connection
    
    if not tunnel_connection:
        public_socket.send(b"HTTP/1.1 503 Service Unavailable\r\n\r\nNo tunnel active")
        public_socket.close()
        return
    
    try:
        # Receive browser request
        request_data = public_socket.recv(8192)
        if not request_data:
            public_socket.close()
            return
            
        print(f"📤 Forwarding request from browser to client (size: {len(request_data)} bytes)")
        
        # Forward to local client
        tunnel_connection.send(request_data)
        
        # Get response from client (with timeout)
        tunnel_connection.settimeout(10)
        response_data = tunnel_connection.recv(8192)
        
        print(f"📥 Received response from client (size: {len(response_data)} bytes)")
        
        # Send back to browser
        public_socket.send(response_data)
        public_socket.close()  # Important: Close the connection
        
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
tunnel_server.bind(('127.0.0.1', TUNNEL_PORT))
tunnel_server.listen(10)
print(f"🚀 LOCAL Tunnel server running on port {TUNNEL_PORT}")

# Start public HTTP listener
public_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
public_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
public_server.bind(('127.0.0.1', PUBLIC_PORT))
public_server.listen(10)
print(f"🌐 LOCAL Public server running on port {PUBLIC_PORT}")
print("="*50)
print("✅ LOCAL TEST SYSTEM READY!")
print(f"📌 Browser URL: http://localhost:{PUBLIC_PORT}")
print(f"📌 Client connects to: localhost:{TUNNEL_PORT}")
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