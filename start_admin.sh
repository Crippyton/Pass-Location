#!/bin/bash

echo "========================================"
echo "   PassLocation Admin Panel"
echo "========================================"
echo

# Verificar se Python está instalado
if ! command -v python3 &> /dev/null; then
    echo "ERRO: Python3 não encontrado!"
    echo "Por favor, instale Python 3.7+ e tente novamente."
    exit 1
fi

# Verificar se os arquivos necessários existem
if [ ! -f "admin_app.py" ]; then
    echo "ERRO: Arquivo admin_app.py não encontrado!"
    exit 1
fi

# Instalar dependências se necessário
echo "Verificando dependências..."
pip3 install -r requirements_admin.txt

echo
echo "========================================"
echo "   Sistema iniciando..."
echo "========================================"
echo
echo "Acesse: http://localhost:5000"
echo
echo "Credenciais:"
echo "Email: washingtonrocha.dev@gmail.com"
echo "Senha: 94895255Rc@#"
echo
echo "Para parar o servidor, pressione Ctrl+C"
echo

# Iniciar servidor
python3 admin_app.py
