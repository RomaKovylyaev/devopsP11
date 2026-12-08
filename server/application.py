import http.server
import socketserver

PORT = 8000


class TestMe():
    def take_five(self):
        return 4

    def port(self):
        return PORT


if __name__ == '__main__':
    HANDLER = http.server.SimpleHTTPRequestHandler

    with socketserver.TCPServer(("", PORT), HANDLER) as httpd:
        print("serving at port", PORT)
        httpd.serve_forever()
