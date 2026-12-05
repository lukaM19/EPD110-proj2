import socket
import threading
import time
from stats import Stats

class Tello:
    def __init__(self):
        self.local_ip = ''
        self.local_port = 8889
        self.tello_ip = '192.168.10.1'
        self.tello_port = 8889
        self.tello_adderss = (self.tello_ip, self.tello_port)
        self.log = []
        self.lock = threading.Lock()
        self.MAX_TIME_OUT = 15.0

        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # socket for sending cmd
        self.socket.bind((self.local_ip, self.local_port))

        # thread for receiving cmd ack (started last so self.log exists)
        self.receive_thread = threading.Thread(target=self._receive_thread)
        self.receive_thread.daemon = True
        self.receive_thread.start()

    def send_command(self, command):
        with self.lock:  # KeepAlive and main thread both send commands
            self.log.append(Stats(command, len(self.log)))
            self.socket.sendto(command.encode('utf-8'), self.tello_adderss)
            print('sending command: %s to %s' % (command, self.tello_ip))

            start = time.time()
            while not self.log[-1].got_response():
                if time.time() - start > self.MAX_TIME_OUT:
                    print('Max timeout exceeded... command %s' % command)
                    return
                time.sleep(0.01)
            print('Done!!! sent command: %s to %s' % (command, self.tello_ip))

    def _receive_thread(self):
        while True:
            try:
                self.response, ip = self.socket.recvfrom(1024)
                print('from %s: %s' % (ip, self.response))
                if self.log and not self.log[-1].got_response():
                    self.log[-1].add_response(self.response)
                # otherwise it's a late/stray reply; ignore it
            except Exception as exc:
                print("Caught exception in receive thread: %s" % exc)

    def on_close(self):
        pass
        # for ip in self.tello_ip_list:
        #     self.socket.sendto('land'.encode('utf-8'), (ip, 8889))
        # self.socket.close()

    def get_log(self):
        return self.log

