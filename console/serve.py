# serve.py — локальный сервер для просмотра PROJECT_OS в браузере
import http.server, socketserver, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)) or '.')
os.chdir('..')
PORT=int(sys.argv[1]) if len(sys.argv)>1 else 8000
with socketserver.TCPServer(("0.0.0.0",PORT),http.server.SimpleHTTPRequestHandler) as httpd:
    print(f"PROJECT_OS: http://localhost:{PORT}/index.html")
    httpd.serve_forever()
