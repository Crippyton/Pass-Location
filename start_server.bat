@echo off
echo ========================================
echo    PassLocation - Sistema de Localizacao
echo ========================================
echo.
echo Iniciando servidor Python...
echo.

REM Verificar se Python esta instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python nao encontrado!
    echo Por favor, instale Python 3.7+ e tente novamente.
    pause
    exit /b 1
)

REM Verificar se os arquivos necessarios existem
if not exist "server.py" (
    echo ERRO: Arquivo server.py nao encontrado!
    pause
    exit /b 1
)

if not exist "email_config.py" (
    echo ERRO: Arquivo email_config.py nao encontrado!
    echo Por favor, configure suas credenciais de email primeiro.
    pause
    exit /b 1
)

REM Instalar dependencias se necessario
echo Verificando dependencias...
pip install -r requirements.txt

echo.
echo ========================================
echo    Servidor iniciando...
echo ========================================
echo.
echo Acesse: http://localhost:8000
echo.
echo Para parar o servidor, pressione Ctrl+C
echo.

REM Iniciar servidor
python server.py

pause
