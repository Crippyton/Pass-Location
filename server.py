#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Servidor Python para PassLocation
Recebe dados do JavaScript e envia e-mails automaticamente
"""

import json
import os
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import subprocess
from datetime import datetime

class PassLocationHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        """Servir arquivos estáticos"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/':
            # Servir index.html
            self.serve_file('index.html')
        elif parsed_path.path == '/send_email':
            # Endpoint para envio de e-mail
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                "message": "Use POST para enviar dados de localização",
                "timestamp": datetime.now().isoformat()
            }
            self.wfile.write(json.dumps(response).encode())
        else:
            # Servir outros arquivos
            file_path = parsed_path.path.lstrip('/')
            if os.path.exists(file_path):
                self.serve_file(file_path)
            else:
                self.send_error(404, "File not found")
    
    def do_POST(self):
        """Processar envio de e-mail"""
        if self.path == '/send_email':
            try:
                # Ler dados JSON
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                location_data = json.loads(post_data.decode('utf-8'))
                
                # Enviar e-mail via script Python
                success = self.send_email_via_script(location_data)
                
                # Resposta
                response = {
                    "success": success,
                    "timestamp": datetime.now().isoformat()
                }
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(response).encode())
                
            except Exception as e:
                # Erro
                response = {
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }
                
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(response).encode())
        else:
            self.send_error(404, "Endpoint not found")
    
    def serve_file(self, file_path):
        """Servir arquivo estático"""
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
            
            # Determinar tipo de conteúdo
            content_type = 'text/html'
            if file_path.endswith('.css'):
                content_type = 'text/css'
            elif file_path.endswith('.js'):
                content_type = 'application/javascript'
            elif file_path.endswith('.png'):
                content_type = 'image/png'
            elif file_path.endswith('.jpg') or file_path.endswith('.jpeg'):
                content_type = 'image/jpeg'
            
            self.send_response(200)
            self.send_header('Content-type', content_type)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(content)
            
        except FileNotFoundError:
            self.send_error(404, "File not found")
        except Exception as e:
            self.send_error(500, f"Error serving file: {str(e)}")
    
    def send_email_via_script(self, location_data):
        """Enviar e-mail usando script Python"""
        try:
            # Converter dados para JSON string
            json_data = json.dumps(location_data)
            
            # Executar script Python
            result = subprocess.run([
                sys.executable, 'send_email.py', json_data
            ], capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                # Parse da resposta
                response = json.loads(result.stdout)
                return response.get('success', False)
            else:
                print(f"Erro no script Python: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            print("Timeout ao executar script de e-mail")
            return False
        except Exception as e:
            print(f"Erro ao executar script de e-mail: {str(e)}")
            return False
    
    def log_message(self, format, *args):
        """Log personalizado"""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {format % args}")

def run_server(port=8000):
    """Executar servidor"""
    server_address = ('', port)
    httpd = HTTPServer(server_address, PassLocationHandler)
    
    print(f"🚀 Servidor PassLocation iniciado na porta {port}")
    print(f"📧 Sistema de envio automático de e-mails ativo")
    print(f"🌐 Acesse: http://localhost:{port}")
    print("=" * 50)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Servidor interrompido pelo usuário")
        httpd.server_close()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Servidor PassLocation')
    parser.add_argument('--port', type=int, default=8000, help='Porta do servidor (padrão: 8000)')
    args = parser.parse_args()
    
    run_server(args.port)
