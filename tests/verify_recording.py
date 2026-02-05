import socket
import time
import threading
import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.udp_sender import UDPSender
from src.udp_listener import UDPListener

TEST_FILENAME = "test_received_data.txt"

def on_receive_record(data, addr):
    # Mimic the GUI logic for recording
    with open(TEST_FILENAME, "a") as f:
        f.write(f"{data}\n")

def test_recording():
    # Cleanup previous run
    if os.path.exists(TEST_FILENAME):
        os.remove(TEST_FILENAME)
        
    ip = "127.0.0.1"
    port = 10112 # Use different port to avoid conflict
    
    # Start Listener with recording callback
    listener = UDPListener(ip, port, on_receive_record)
    listener.start()
    time.sleep(1) 
    
    # Start Sender
    sender = UDPSender(ip, port)
    message = "$TEST,RECORD,123*00"
    
    print(f"Sending: {message}")
    sender.send(message)
    
    time.sleep(1)
    
    listener.stop()
    sender.close()
    
    # Check file
    if os.path.exists(TEST_FILENAME):
        with open(TEST_FILENAME, "r") as f:
            content = f.read().strip()
            print(f"File content: {content}")
            if message in content:
                print("SUCCESS: Message recorded to file.")
                os.remove(TEST_FILENAME)
                sys.exit(0)
            else:
                print("FAILURE: Message not found in file.")
                sys.exit(1)
    else:
        print("FAILURE: File was not created.")
        sys.exit(1)

if __name__ == "__main__":
    test_recording()
