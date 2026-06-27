from http.server import ThreadingHTTPServer, HTTPServer, BaseHTTPRequestHandler
import http.client
from operator import contains
import threading
import time
from config import servers


def health_check_loop():
    
    while True:
        # add backend check logic here
        for i, backend in enumerate(servers):
            host, port = backend.split(":")
            outgoing_headers = {
                'Host': backend,
            }

            try:
                # get /health on the backend
                conn = http.client.HTTPConnection(host, int(port))
                conn.request("GET", '/health', headers=outgoing_headers)
                resp = conn.getresponse()

                status = resp.status

                if status == 200:
                    ProxyHandler.server_state[i] = True
                else:
                    ProxyHandler.server_state[i] = False
                    
            except ConnectionRefusedError:
                ProxyHandler.server_state[i] = False

        time.sleep(5)


class ProxyHandler(BaseHTTPRequestHandler):

    counter = 0
    lock = threading.Lock()
    server_state = [True for i in servers]    

    def do_GET(self):
        # 1. get the path and headers
        path = self.path
        headers = self.headers
        print(self.client_address)
        # 2. preprocess and generate request headers
        outgoing_headers = dict(headers)

        # rewrite the host and X-Forwarded-For
        # to maintain concurrency and erase race condition we are going to apply the lock here

        with ProxyHandler.lock:
            # update the counter
            checked = 0
            while (True):
                # increment the counter
                if (checked == len(servers)):
                    # throw error all servers are dead
                    self.send_response(502)
                    self.end_headers()
                    self.wfile.write(b'{"error":"all servers are dead"}')
                    return

                ProxyHandler.counter = (ProxyHandler.counter + 1) % len(servers)
                if (ProxyHandler.server_state[ProxyHandler.counter]): 
                    choosen_index = ProxyHandler.counter
                    break

                checked += 1

            server_url = servers[choosen_index]
 
        host, port = server_url.split(":")

        outgoing_headers['Host'] = server_url
        outgoing_headers['X-Forwarded-For'] = self.client_address[0]
        
        # 3. establish connection and send the request
        try:
            conn = http.client.HTTPConnection(host, int(port))
            conn.request("GET", self.path, headers=outgoing_headers)
            resp = conn.getresponse()

            status = resp.status 
            body = resp.read()
        
            self.send_response(status)
            self.end_headers()
            self.wfile.write(body)
        
        except ConnectionRefusedError:
            # mark this server dead
            ProxyHandler.server_state[choosen_index] = False
            self.send_response(503)
            self.end_headers()
            self.wfile.write(b'{"error":"this server is dead!"}')


        
t = threading.Thread(target=health_check_loop, daemon=True)
t.start()

server = ThreadingHTTPServer(('127.0.0.1', 8080), ProxyHandler)
server.serve_forever()