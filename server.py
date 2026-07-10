import asyncio
import websockets
import socket

PORT = 443  # Render allows WebSockets on 443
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
                    if not chunk: break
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
    async with websockets.serve(handler, "0.0.0.0", PORT):
        print(f"🚀 WebSocket Tunnel running on port {PORT}")
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())