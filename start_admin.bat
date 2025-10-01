@echo off
echo ========================================
echo    PassLocation Admin Panel
echo ========================================
echo.
echo Iniciando sistema administrativo...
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
if not exist "admin_app.py" (
    echo ERRO: Arquivo admin_app.py nao encontrado!
    pause
    exit /b 1
)

REM Instalar dependencias se necessario
echo Verificando dependencias...
pip install -r requirements_admin.txt

echo.
echo ========================================
echo    Verificando Ngrok...
echo ========================================
echo.

REM Verificar se ngrok esta instalado
python -c "import subprocess; exit(0 if subprocess.run(['ngrok', 'version'], capture_output=True).returncode == 0 else 1)" >nul 2>&1
if errorlevel 1 (
    echo Ngrok nao encontrado. Instalando...
    python install_ngrok.py
    echo.
) else (
    echo Ngrok ja esta instalado!
    echo.
)

echo ========================================
echo    Sistema iniciando...
echo ========================================
echo.
echo Acesse: http://localhost:5000
echo.
echo Credenciais:
echo Email: washingtonrocha.dev@gmail.com
echo Senha: 94895255Rc@#
echo.
echo NOVO: Agora voce pode gerar links publicos com Ngrok!
echo Acesse a pagina de Links para usar esta funcionalidade.
echo.
echo Para parar o servidor, pressione Ctrl+C
echo.

REM Iniciar servidor
python admin_app_simple.py

pause
