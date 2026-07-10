import socket
import threading
import os

# Get Render's assigned port
PORT = int(os.environ.get('PORT', 10000))

# Store the tunnel connection
tunnel_connection = None

def handle_tunnel(client_socket):
    global tunnel_connection
    print(f"✅ Local client connected! Setting tunnel...")
    tunnel_connection = client_socket
    
    # Send a "connected" message to the client
    try:
        client_socket.send(b"CONNECTED")
    except:
        pass
    
    # Keep connection alive
    while True:
        try:
            data = client_socket.recv(1024)
            if not data:
                break
        except:
            break
    
    print(f"❌ Local client disconnected")
    tunnel_connection = None

def handle_browser_request(public_socket):
    global tunnel_connection
    
    if not tunnel_connection:
        print("⚠️ No tunnel active! Sending 503...")
        public_socket.send(b"HTTP/1.1 503 Service Unavailable\r\n\r\nNo tunnel active")
        public_socket.close()
        return
    
    try:
        # Receive browser request
        request_data = public_socket.recv(8192)
        if not request_data:
            public_socket.close()
            return
            
        print(f"📤 Forwarding request to client")
        
        # Forward to client
        tunnel_connection.send(request_data)
        
        # Get response
        tunnel_connection.settimeout(10)
        response_data = tunnel_connection.recv(8192)
        
        print(f"📥 Received response from client")
        public_socket.send(response_data)
        public_socket.close()
        
    except socket.timeout:
        print("⏰ Client timeout!")
        public_socket.send(b"HTTP/1.1 504 Gateway Timeout\r\n\r\nClient timeout")
        public_socket.close()
    except Exception as e:
        print(f"❌ Error: {e}")
        public_socket.close()

# Start server on Render's port
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(('0.0.0.0', PORT))
server.listen(10)
print(f"🚀 Render server running on port {PORT}")
print("✅ Ready for connections!")
print("Waiting for client to connect...")

while True:
    try:
        server.settimeout(1.0)
        client_socket, address = server.accept()
        print(f"📞 Incoming connection from {address}")
        
        # Check if this is a tunnel client or a browser
        # We'll read the first few bytes to decide
        client_socket.settimeout(2.0)
        try:
            first_data = client_socket.recv(16)
            if first_data.startswith(b"TUNNEL"):
                # This is a tunnel client
                print("🔗 Identified as TUNNEL client")
                threading.Thread(target=handle_tunnel, args=(client_socket,), daemon=True).start()
            else:
                # This is a browser request
                print("🌐 Identified as BROWSER request")
                # Reconstruct the full request
                full_data = first_data + client_socket.recv(8192 - len(first_data))
                # Put it back in a new socket
                public_socket = client_socket
                # Handle it
                handle_browser_request(public_socket)
        except:
            # If we can't read, assume it's a tunnel
            print("🔗 Identified as TUNNEL client (fallback)")
            threading.Thread(target=handle_tunnel, args=(client_socket,), daemon=True).start()
            
    except socket.timeout:
        pass
    except Exception as e:
        print(f"❌ Server error: {e}")