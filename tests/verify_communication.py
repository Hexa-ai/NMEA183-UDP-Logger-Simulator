import socket
import time
import threading
import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.udp_sender import UDPSender
from src.udp_listener import UDPListener

RECEIVED_MESSAGES = []

def on_receive(data, addr):
    print(f"Received: {data} from {addr}")
    RECEIVED_MESSAGES.append(data)

def test_communication():
    ip = "127.0.0.1"
    port = 10111
    
    # Start Listener
    listener = UDPListener(ip, port, on_receive)
    listener.start()
    time.sleep(1) # Wait for start
    
    # Start Sender
    sender = UDPSender(ip, port)
    message = "$TEST,1,2,3*00"
    
    print(f"Sending: {message}")
    sender.send(message)
    
    time.sleep(1) # Wait for receive
    
    listener.stop()
    sender.close()
    
    if message in RECEIVED_MESSAGES:
        print("SUCCESS: Message received correctly.")
        sys.exit(0)
    else:
        print(f"FAILURE: Message not received. Received: {RECEIVED_MESSAGES}")
        sys.exit(1)

if __name__ == "__main__":
    test_communication()
