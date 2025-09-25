#!/bin/bash

echo "========================================"
echo "   PassLocation - Sistema de Localização"
echo "========================================"
echo

# Verificar se Python está instalado
if ! command -v python3 &> /dev/null; then
    echo "ERRO: Python3 não encontrado!"
    echo "Por favor, instale Python 3.7+ e tente novamente."
    exit 1
fi

# Verificar se os arquivos necessários existem
if [ ! -f "server.py" ]; then
    echo "ERRO: Arquivo server.py não encontrado!"
    exit 1
fi

if [ ! -f "email_config.py" ]; then
    echo "ERRO: Arquivo email_config.py não encontrado!"
    echo "Por favor, configure suas credenciais de email primeiro."
    exit 1
fi

# Instalar dependências se necessário
echo "Verificando dependências..."
pip3 install -r requirements.txt

echo
echo "========================================"
echo "   Servidor iniciando..."
echo "========================================"
echo
echo "Acesse: http://localhost:8000"
echo
echo "Para parar o servidor, pressione Ctrl+C"
echo

# Iniciar servidor
python3 server.py
