#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de Envio de E-mail - PassLocation
Executado pelo JavaScript para envio automático
"""

import sys
import json
import os
from datetime import datetime

# Importar configurações e sender
try:
    from email_config import ACTIVE_CONFIG
    from email_sender import LocationEmailSender
except ImportError:
    print(json.dumps({
        "success": False, 
        "error": "Módulos não encontrados. Verifique se email_config.py e email_sender.py estão no mesmo diretório.",
        "timestamp": datetime.now().isoformat()
    }))
    sys.exit(1)

def main():
    """
    Função principal para envio de e-mail
    """
    try:
        # Verificar se há dados de entrada
        if len(sys.argv) < 2:
            print(json.dumps({
                "success": False,
                "error": "Nenhum dado fornecido",
                "timestamp": datetime.now().isoformat()
            }))
            return
        
        # Ler dados JSON do argumento
        location_data_json = sys.argv[1]
        location_data = json.loads(location_data_json)
        
        # Criar sender com configuração ativa
        sender = LocationEmailSender()
        sender.smtp_server = ACTIVE_CONFIG["smtp_server"]
        sender.smtp_port = ACTIVE_CONFIG["smtp_port"]
        sender.email_from = ACTIVE_CONFIG["email_from"]
        sender.email_password = ACTIVE_CONFIG["email_password"]
        sender.email_to = ACTIVE_CONFIG["email_to"]
        
        # Enviar e-mail
        success = sender.send_location_email(location_data)
        
        # Retornar resultado
        result = {
            "success": success,
            "timestamp": datetime.now().isoformat(),
            "email_from": sender.email_from,
            "email_to": sender.email_to
        }
        
        if not success:
            result["error"] = "Falha ao enviar e-mail"
        
        print(json.dumps(result))
        
    except json.JSONDecodeError as e:
        print(json.dumps({
            "success": False,
            "error": f"Erro ao decodificar JSON: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }))
    except Exception as e:
        print(json.dumps({
            "success": False,
            "error": f"Erro inesperado: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }))

if __name__ == "__main__":
    main()
