#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sistema de Envio Automático de E-mails - PassLocation
Envia informações de localização automaticamente sem intervenção do usuário
"""

import smtplib
import json
import base64
import os
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from datetime import datetime
import requests
from io import BytesIO

class LocationEmailSender:
    def __init__(self):
        # Configurações do Gmail (você pode alterar para outro provedor)
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 587
        self.email_from = "washingtonrocha.dev@gmail.com"  # Seu e-mail
        self.email_password = "sua_senha_de_app_aqui"  # Senha de app do Gmail
        self.email_to = "washingtonrocha.dev@gmail.com"  # E-mail de destino
        
    def send_location_email(self, location_data):
        """
        Envia e-mail com todas as informações de localização
        """
        try:
            # Criar mensagem
            msg = MIMEMultipart()
            msg['From'] = self.email_from
            msg['To'] = self.email_to
            msg['Subject'] = f"📍 Localização Automática - {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
            
            # Criar corpo do e-mail em HTML
            html_body = self.create_html_email(location_data)
            msg.attach(MIMEText(html_body, 'html', 'utf-8'))
            
            # Adicionar foto se existir
            if location_data.get('photo_base64'):
                self.attach_photo(msg, location_data['photo_base64'])
            
            # Enviar e-mail
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email_from, self.email_password)
            
            text = msg.as_string()
            server.sendmail(self.email_from, self.email_to, text)
            server.quit()
            
            print("✅ E-mail enviado com sucesso!")
            return True
            
        except Exception as e:
            print(f"❌ Erro ao enviar e-mail: {str(e)}")
            return False
    
    def create_html_email(self, data):
        """
        Cria o corpo do e-mail em HTML com todas as informações
        """
        timestamp = datetime.now().strftime('%d/%m/%Y às %H:%M:%S')
        
        html = f"""
        <!DOCTYPE html>
        <html lang="pt-BR">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Localização Automática</title>
            <style>
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 800px;
                    margin: 0 auto;
                    padding: 20px;
                    background-color: #f5f5f5;
                }}
                .container {{
                    background: white;
                    padding: 30px;
                    border-radius: 10px;
                    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                }}
                .header {{
                    text-align: center;
                    border-bottom: 3px solid #667eea;
                    padding-bottom: 20px;
                    margin-bottom: 30px;
                }}
                .header h1 {{
                    color: #667eea;
                    margin: 0;
                    font-size: 28px;
                }}
                .header p {{
                    color: #666;
                    margin: 10px 0 0 0;
                }}
                .info-grid {{
                    display: grid;
                    grid-template-columns: 1fr 1fr;
                    gap: 20px;
                    margin-bottom: 30px;
                }}
                .info-section {{
                    background: #f8f9fa;
                    padding: 20px;
                    border-radius: 8px;
                    border-left: 4px solid #667eea;
                }}
                .info-section h3 {{
                    margin: 0 0 15px 0;
                    color: #667eea;
                    font-size: 18px;
                }}
                .info-item {{
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 10px;
                    padding: 8px 0;
                    border-bottom: 1px solid #eee;
                }}
                .info-item:last-child {{
                    border-bottom: none;
                }}
                .info-label {{
                    font-weight: 600;
                    color: #555;
                }}
                .info-value {{
                    color: #333;
                    font-family: 'Courier New', monospace;
                }}
                .links {{
                    text-align: center;
                    margin: 30px 0;
                }}
                .link-btn {{
                    display: inline-block;
                    margin: 10px;
                    padding: 12px 24px;
                    background: #667eea;
                    color: white;
                    text-decoration: none;
                    border-radius: 6px;
                    font-weight: 600;
                    transition: background 0.3s;
                }}
                .link-btn:hover {{
                    background: #5a67d8;
                }}
                .footer {{
                    text-align: center;
                    margin-top: 30px;
                    padding-top: 20px;
                    border-top: 1px solid #eee;
                    color: #666;
                    font-size: 14px;
                }}
                .photo-section {{
                    text-align: center;
                    margin: 20px 0;
                }}
                .photo-section img {{
                    max-width: 100%;
                    border-radius: 8px;
                    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                }}
                .quality-bad {{ color: #e53e3e; font-weight: bold; }}
                .quality-good {{ color: #38a169; font-weight: bold; }}
                .quality-medium {{ color: #d69e2e; font-weight: bold; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>📍 PassLocation</h1>
                    <p>Relatório de Localização Automática</p>
                    <p><strong>Enviado em:</strong> {timestamp}</p>
                </div>
                
                <div class="info-grid">
                    <div class="info-section">
                        <h3>🌍 Informações de Localização</h3>
                        <div class="info-item">
                            <span class="info-label">Latitude:</span>
                            <span class="info-value">{data.get('latitude', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Longitude:</span>
                            <span class="info-value">{data.get('longitude', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Precisão:</span>
                            <span class="info-value">{data.get('accuracy', 'N/A')} metros</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Qualidade:</span>
                            <span class="info-value {self.get_quality_class(data.get('quality', ''))}">{data.get('quality', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Altitude:</span>
                            <span class="info-value">{data.get('altitude', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Direção:</span>
                            <span class="info-value">{data.get('heading', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Velocidade:</span>
                            <span class="info-value">{data.get('speed', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Método:</span>
                            <span class="info-value">{data.get('method', 'N/A')}</span>
                        </div>
                    </div>
                    
                    <div class="info-section">
                        <h3>💻 Informações do Dispositivo</h3>
                        <div class="info-item">
                            <span class="info-label">IP Público:</span>
                            <span class="info-value">{data.get('public_ip', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Sistema Operacional:</span>
                            <span class="info-value">{data.get('os', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Navegador:</span>
                            <span class="info-value">{data.get('browser', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Versão:</span>
                            <span class="info-value">{data.get('browser_version', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Idioma:</span>
                            <span class="info-value">{data.get('language', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Fuso Horário:</span>
                            <span class="info-value">{data.get('timezone', 'N/A')}</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">Resolução:</span>
                            <span class="info-value">{data.get('screen_resolution', 'N/A')}</span>
                        </div>
                    </div>
                </div>
                
                <div class="links">
                    <a href="{data.get('google_maps_url', '#')}" class="link-btn" target="_blank">
                        🗺️ Ver no Google Maps
                    </a>
                    <a href="{data.get('plus_codes_url', '#')}" class="link-btn" target="_blank">
                        ➕ Ver Plus Codes
                    </a>
                </div>
                
                {self.create_photo_section(data)}
                
                <div class="footer">
                    <p>Este e-mail foi enviado automaticamente pelo sistema PassLocation</p>
                    <p>📍 Sistema de Localização em Tempo Real</p>
                </div>
            </div>
        </body>
        </html>
        """
        return html
    
    def get_quality_class(self, quality):
        """Retorna classe CSS baseada na qualidade da localização"""
        if 'Muito Baixo' in quality or 'Baixo' in quality:
            return 'quality-bad'
        elif 'Médio' in quality:
            return 'quality-medium'
        elif 'Alto' in quality or 'Excelente' in quality:
            return 'quality-good'
        return ''
    
    def create_photo_section(self, data):
        """Cria seção da foto se existir"""
        if data.get('photo_base64'):
            return f"""
                <div class="photo-section">
                    <h3>📷 Foto da Localização</h3>
                    <img src="data:image/jpeg;base64,{data['photo_base64']}" alt="Foto da localização">
                    <p><em>Foto capturada automaticamente em {data.get('photo_timestamp', 'N/A')}</em></p>
                </div>
            """
        return ""
    
    def attach_photo(self, msg, photo_base64):
        """Anexa foto ao e-mail"""
        try:
            # Decodificar base64
            photo_data = base64.b64decode(photo_base64)
            
            # Criar anexo de imagem
            image = MIMEImage(photo_data)
            image.add_header('Content-Disposition', 'attachment', filename=f'location_photo_{datetime.now().strftime("%Y%m%d_%H%M%S")}.jpg')
            msg.attach(image)
        except Exception as e:
            print(f"Erro ao anexar foto: {str(e)}")

def main():
    """
    Função principal para receber dados via stdin e enviar e-mail
    """
    try:
        # Ler dados JSON do stdin
        input_data = sys.stdin.read()
        location_data = json.loads(input_data)
        
        # Criar sender e enviar e-mail
        sender = LocationEmailSender()
        success = sender.send_location_email(location_data)
        
        # Retornar resultado
        result = {"success": success, "timestamp": datetime.now().isoformat()}
        print(json.dumps(result))
        
    except Exception as e:
        error_result = {"success": False, "error": str(e), "timestamp": datetime.now().isoformat()}
        print(json.dumps(error_result))

if __name__ == "__main__":
    main()
