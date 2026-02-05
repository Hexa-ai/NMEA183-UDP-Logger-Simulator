import socket

class UDPSender:
    def __init__(self, ip, port, multicast_ttl=1):
        self.ip = ip
        self.port = int(port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        
        # Check if address is multicast range (224.0.0.0 to 239.255.255.255) to set TTL
        first_octet = int(self.ip.split('.')[0])
        if 224 <= first_octet <= 239:
            self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, multicast_ttl)
        else:
            # Maybe it's broadcast?
            if self.ip.endswith('.255'):
                self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

    def send(self, message):
        """Sends the message encoded as bytes to the target IP/Port."""
        try:
            if isinstance(message, str):
                message = message.encode('ascii')
            self.sock.sendto(message, (self.ip, self.port))
            return True
        except Exception as e:
            print(f"Error sending UDP: {e}")
            return False

    def close(self):
        self.sock.close()
