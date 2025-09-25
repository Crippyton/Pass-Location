@echo off
echo ========================================
echo    PassLocation Admin Panel - Simples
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
if not exist "admin_app_simple.py" (
    echo ERRO: Arquivo admin_app_simple.py nao encontrado!
    pause
    exit /b 1
)

REM Instalar dependencias basicas
echo Instalando dependencias basicas...
python -m pip install Flask Flask-SQLAlchemy Werkzeug --user

echo.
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
echo Para parar o servidor, pressione Ctrl+C
echo.

REM Iniciar servidor
python admin_app_simple.py

pause
