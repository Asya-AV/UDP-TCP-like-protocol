import socket

packet_size = (1 << 16) - 50
packet_index_size = 10

class UDPBasedProtocol:
    def __init__(self, *, local_addr, remote_addr):
        self.udp_socket = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM) 
        self.remote_addr = remote_addr
        self.udp_socket.bind(local_addr)

    def sendto(self, data):
        return self.udp_socket.sendto(data, self.remote_addr)

    def recvfrom(self, n):
        msg, addr = self.udp_socket.recvfrom(n)
        return msg

    def close(self):
        self.udp_socket.close()

def do_bytes(a : int) -> bytes:
    a_bytes = bytes()
    for _ in range(packet_index_size):
        b = bytes({a % 256})
        a_bytes += b
        a //= 256
    return a_bytes

def do_int(a : bytes) -> int:
    a_int = 0
    for i in range(len(a)):
        a_int += a[i]*pow(256, i)
    return a_int

def add_in_buf(buffer: list, cur):
    for i in range(len(buffer)):
        if (buffer[i][0] == cur[0]): 
            return
        if (buffer[i][0] > cur[0]):
            buffer.insert(i, cur)
            return

    buffer.append(cur)

class MyTCPProtocol(UDPBasedProtocol):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.send_cnt = 0
        self.recv_cnt = 0
        self.buffer = []
        

    def send(self, data: bytes):
        self.udp_socket.settimeout(0.012)
        packets_cnt = (len(data) + packet_size - 1) // packet_size

        for iter in range(0, packets_cnt):
            si = iter*packet_size 
            fi = min((iter+1)*packet_size, len(data))
            send_mes = data[si:fi]

            while (True):
                self.sendto(bytes({1}) + do_bytes(self.send_cnt) + send_mes)
                rec_cnt = 1 
                if (iter == packets_cnt - 1): rec_cnt = 5 
                exit_fl = False

                for i in range(0, rec_cnt):
                    try:
                        rec_mes = self.recvfrom(1 + packet_index_size + packet_size)
                        
                        if (rec_mes[0] != 2):
                            add_in_buf(self.buffer, (do_int(rec_mes[1:packet_index_size+1]), rec_mes[1+packet_index_size:]))
                            self.sendto(bytes({2}) + rec_mes[1:packet_index_size+1])

                        if (rec_mes[0] == 2 and do_int(rec_mes[1:packet_index_size+1]) == self.send_cnt):
                            exit_fl = True
                            break
                        
                    except:
                        break
                    
                if (exit_fl): break
            self.send_cnt += 1

        return len(data)


    def recv(self, n: int):

        self.udp_socket.settimeout(10)
        data = bytes()
        packets_cnt = (n + packet_size - 1) // packet_size

        for iter in range(0, packets_cnt):
            while len(self.buffer) > 0 and self.buffer[0][0] < self.recv_cnt:
                self.buffer.pop(0)
        
            if len(self.buffer) > 0 and self.buffer[0][0] == self.recv_cnt:
                self.recv_cnt += 1
                return self.buffer.pop(0)[1]

            while (True):
                mes_sz = min(packet_size, n - packet_size * iter)
                rec_mes = self.recvfrom(1 + packet_index_size + mes_sz)
                packet_index = do_int(rec_mes[1 : packet_index_size + 1])

                if (rec_mes[0] == 2): continue

                if (self.recv_cnt > packet_index):
                    self.sendto(bytes({2}) + do_bytes(packet_index))

                if (packet_index == self.recv_cnt):
                    send_cnt = 1
                    if (iter == packets_cnt - 1): send_cnt = 5

                    for i in range(0, send_cnt):
                        self.sendto(bytes({2}) + do_bytes(self.recv_cnt))
                    self.recv_cnt += 1
                    data += rec_mes[1 + packet_index_size :]
                    break


        return data
    
    def close(self):
        super().close()
