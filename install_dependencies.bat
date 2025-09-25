@echo off
echo ========================================
echo    Instalando Dependencias - PassLocation
echo ========================================
echo.

REM Verificar se Python esta instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python nao encontrado!
    echo Por favor, instale Python 3.7+ e tente novamente.
    pause
    exit /b 1
)

echo Python encontrado!
python --version
echo.

echo Instalando dependencias...
echo.

REM Instalar cada dependencia individualmente para garantir que funcione
echo [1/6] Instalando Flask...
python -m pip install Flask==2.3.3 --user

echo [2/6] Instalando Flask-SQLAlchemy...
python -m pip install Flask-SQLAlchemy==3.0.5 --user

echo [3/6] Instalando Flask-Login...
python -m pip install Flask-Login==0.6.3 --user

echo [4/6] Instalando Werkzeug...
python -m pip install Werkzeug==2.3.7 --user

echo [5/6] Instalando requests...
python -m pip install requests==2.31.0 --user

echo [6/6] Instalando schedule...
python -m pip install schedule==1.2.0 --user

echo.
echo ========================================
echo    Verificando instalacao...
echo ========================================

REM Verificar se as dependencias foram instaladas
python -c "import flask; print('Flask: OK')" 2>nul || echo "Flask: ERRO"
python -c "import flask_sqlalchemy; print('Flask-SQLAlchemy: OK')" 2>nul || echo "Flask-SQLAlchemy: ERRO"
python -c "import flask_login; print('Flask-Login: OK')" 2>nul || echo "Flask-Login: ERRO"
python -c "import werkzeug; print('Werkzeug: OK')" 2>nul || echo "Werkzeug: ERRO"
python -c "import requests; print('Requests: OK')" 2>nul || echo "Requests: ERRO"
python -c "import schedule; print('Schedule: OK')" 2>nul || echo "Schedule: ERRO"

echo.
echo ========================================
echo    Instalacao concluida!
echo ========================================
echo.
echo Agora execute: start_admin.bat
echo.
pause
