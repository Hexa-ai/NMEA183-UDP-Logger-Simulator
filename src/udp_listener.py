import socket
import threading

class UDPListener(threading.Thread):
    def __init__(self, ip, port, callback, buffer_size=1024):
        """
        Args:
            ip (str): IP address to bind to (e.g., '0.0.0.0').
            port (int): Port to bind to.
            callback (callable): Function to call when data is received. 
                                 Should accept (data, addr).
            buffer_size (int): Size of the receive buffer.
        """
        super().__init__()
        self.ip = ip
        self.port = int(port)
        self.callback = callback
        self.buffer_size = buffer_size
        self.sock = None
        self.running = False
        self.daemon = True # Daemon thread exits when main thread exits

    def run(self):
        self.running = True
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            # Allow reusing address to avoid "Address already in use" errors during quick restarts
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind((self.ip, self.port))
            
            while self.running:
                try:
                    data, addr = self.sock.recvfrom(self.buffer_size)
                    if self.callback:
                        # Decode assuming ASCII/UTF-8 for NMEA
                        try:
                            message = data.decode('ascii', errors='replace').strip()
                        except:
                            message = str(data)
                        self.callback(message, addr)
                except OSError:
                    # Socket closed or error
                    if self.running:
                        print("Socket error in listener.")
                    break
        except Exception as e:
            print(f"Error starting UDP Listener: {e}")
        finally:
            self.cleanup()

    def stop(self):
        self.running = False
        self.cleanup()

    def cleanup(self):
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
            self.sock = None
