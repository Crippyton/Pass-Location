#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de instalação e configuração do ngrok para PassLocation
"""

import os
import sys
import platform
import subprocess
import requests
import zipfile
import shutil
from pathlib import Path

def get_ngrok_download_url():
    """Obtém URL de download do ngrok baseado no sistema operacional"""
    system = platform.system().lower()
    arch = platform.machine().lower()
    
    if system == "windows":
        if "64" in arch or "x86_64" in arch:
            return "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-windows-amd64.zip"
        else:
            return "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-windows-386.zip"
    elif system == "darwin":  # macOS
        if "arm" in arch or "aarch64" in arch:
            return "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-darwin-arm64.zip"
        else:
            return "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-darwin-amd64.zip"
    elif system == "linux":
        if "arm" in arch or "aarch64" in arch:
            return "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-arm64.zip"
        else:
            return "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-amd64.zip"
    else:
        raise Exception(f"Sistema operacional não suportado: {system}")

def download_ngrok():
    """Baixa e instala o ngrok"""
    print("🔄 Baixando ngrok...")
    
    try:
        url = get_ngrok_download_url()
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        # Criar diretório temporário
        temp_dir = Path("temp_ngrok")
        temp_dir.mkdir(exist_ok=True)
        
        # Baixar arquivo
        zip_path = temp_dir / "ngrok.zip"
        with open(zip_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        print("✅ Download concluído!")
        
        # Extrair arquivo
        print("🔄 Extraindo ngrok...")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(temp_dir)
        
        # Mover executável para diretório do projeto
        extracted_files = list(temp_dir.glob("ngrok*"))
        if extracted_files:
            ngrok_exe = extracted_files[0]
            target_path = Path("ngrok.exe" if platform.system() == "Windows" else "ngrok")
            
            shutil.move(str(ngrok_exe), str(target_path))
            
            # Tornar executável no Linux/macOS
            if platform.system() != "Windows":
                os.chmod(target_path, 0o755)
            
            print(f"✅ Ngrok instalado em: {target_path.absolute()}")
            
            # Limpar arquivos temporários
            shutil.rmtree(temp_dir)
            
            return True
        else:
            print("❌ Erro: Arquivo ngrok não encontrado no ZIP")
            return False
            
    except Exception as e:
        print(f"❌ Erro ao baixar ngrok: {e}")
        return False

def check_ngrok_installed():
    """Verifica se ngrok está instalado"""
    try:
        result = subprocess.run(['ngrok', 'version'], capture_output=True, text=True, timeout=5)
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False

def configure_ngrok_token():
    """Configura o token de autenticação do ngrok"""
    print("\n🔑 Configuração do Token de Autenticação")
    print("=" * 50)
    print("Para usar o ngrok, você precisa de um token de autenticação.")
    print("1. Acesse: https://dashboard.ngrok.com/get-started/your-authtoken")
    print("2. Faça login ou crie uma conta")
    print("3. Copie seu authtoken")
    print()
    
    token = input("Cole seu authtoken aqui (ou pressione Enter para pular): ").strip()
    
    if token:
        try:
            # Configurar token
            result = subprocess.run(['ngrok', 'config', 'add-authtoken', token], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                print("✅ Token configurado com sucesso!")
                return True
            else:
                print(f"❌ Erro ao configurar token: {result.stderr}")
                return False
        except Exception as e:
            print(f"❌ Erro ao configurar token: {e}")
            return False
    else:
        print("⚠️  Token não configurado. Você pode configurar depois com:")
        print("   ngrok config add-authtoken SEU_TOKEN")
        return False

def test_ngrok():
    """Testa se ngrok está funcionando"""
    print("\n🧪 Testando ngrok...")
    
    try:
        # Iniciar ngrok em background
        process = subprocess.Popen(['ngrok', 'http', '5000', '--log=stdout'], 
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Aguardar inicialização
        import time
        time.sleep(3)
        
        # Verificar se processo ainda está rodando
        if process.poll() is not None:
            print("❌ Ngrok não conseguiu iniciar")
            return False
        
        # Testar API
        try:
            response = requests.get('http://localhost:4040/api/tunnels', timeout=5)
            if response.status_code == 200:
                tunnels = response.json().get('tunnels', [])
                if tunnels:
                    public_url = tunnels[0].get('public_url')
                    print(f"✅ Ngrok funcionando! URL de teste: {public_url}")
                    
                    # Parar processo
                    process.terminate()
                    return True
        except requests.RequestException:
            pass
        
        # Parar processo
        process.terminate()
        print("❌ Não foi possível obter URL pública")
        return False
        
    except Exception as e:
        print(f"❌ Erro ao testar ngrok: {e}")
        return False

def main():
    """Função principal"""
    print("🚀 Instalador do Ngrok para PassLocation")
    print("=" * 50)
    
    # Verificar se já está instalado
    if check_ngrok_installed():
        print("✅ Ngrok já está instalado!")
        configure_ngrok_token()
        test_ngrok()
        return
    
    # Instalar ngrok
    if not download_ngrok():
        print("❌ Falha na instalação do ngrok")
        sys.exit(1)
    
    # Configurar token
    configure_ngrok_token()
    
    # Testar
    test_ngrok()
    
    print("\n🎉 Instalação concluída!")
    print("Agora você pode usar links públicos no PassLocation Admin!")

if __name__ == "__main__":
    main()
