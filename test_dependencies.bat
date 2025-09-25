@echo off
echo ========================================
echo    Teste de Dependencias - PassLocation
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

echo Testando dependencias...
python test_dependencies.py

echo.
echo ========================================
echo    Teste concluido!
echo ========================================
echo.
pause
