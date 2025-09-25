#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configurações de E-mail - PassLocation
Configure suas credenciais de e-mail aqui
"""

# ==================== CONFIGURAÇÕES DE E-MAIL ====================

# Gmail Configuration
GMAIL_CONFIG = {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "email_from": "washingtonrocha.dev@gmail.com",  # Seu e-mail Gmail
    "email_password": "thxhsxqrgcmjqdgb",     # Senha de app do Gmail
    "email_to": "washingtonrocha.dev@gmail.com"    # E-mail de destino
}

# Outlook/Hotmail Configuration (alternativa)
OUTLOOK_CONFIG = {
    "smtp_server": "smtp-mail.outlook.com",
    "smtp_port": 587,
    "email_from": "seu_email@outlook.com",
    "email_password": "sua_senha",
    "email_to": "washingtonrocha.dev@gmail.com"
}

# Yahoo Configuration (alternativa)
YAHOO_CONFIG = {
    "smtp_server": "smtp.mail.yahoo.com",
    "smtp_port": 587,
    "email_from": "seu_email@yahoo.com",
    "email_password": "sua_senha_de_app",
    "email_to": "washingtonrocha.dev@gmail.com"
}

# ==================== INSTRUÇÕES DE CONFIGURAÇÃO ====================

"""
INSTRUÇÕES PARA CONFIGURAR O GMAIL:

1. Ative a verificação em duas etapas na sua conta Google
2. Gere uma "Senha de App" específica para este aplicativo:
   - Vá para: https://myaccount.google.com/apppasswords
   - Selecione "Aplicativo" e "Outro (nome personalizado)"
   - Digite "PassLocation" como nome
   - Copie a senha gerada (16 caracteres)
   - Cole no campo "email_password" acima

3. Substitua "sua_senha_de_app_aqui" pela senha gerada

ALTERNATIVAS:
- Use Outlook/Hotmail: Configure OUTLOOK_CONFIG
- Use Yahoo: Configure YAHOO_CONFIG
- Use outro provedor: Ajuste smtp_server e smtp_port conforme necessário

PROVEDORES COMUNS:
- Gmail: smtp.gmail.com:587
- Outlook: smtp-mail.outlook.com:587
- Yahoo: smtp.mail.yahoo.com:587
- Hotmail: smtp-mail.outlook.com:587
"""

# Configuração ativa (altere para GMAIL_CONFIG, OUTLOOK_CONFIG ou YAHOO_CONFIG)
ACTIVE_CONFIG = GMAIL_CONFIG
