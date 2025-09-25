#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Teste de Dependências - PassLocation Admin
Verifica se todas as dependências estão instaladas corretamente
"""

import sys

def test_import(module_name, package_name=None):
    """Testa se um módulo pode ser importado"""
    try:
        __import__(module_name)
        print(f"✅ {package_name or module_name}: OK")
        return True
    except ImportError as e:
        print(f"❌ {package_name or module_name}: ERRO - {e}")
        return False

def main():
    print("=" * 50)
    print("    TESTE DE DEPENDÊNCIAS - PassLocation")
    print("=" * 50)
    print()
    
    # Lista de dependências para testar
    dependencies = [
        ("flask", "Flask"),
        ("flask_sqlalchemy", "Flask-SQLAlchemy"),
        ("werkzeug", "Werkzeug"),
        ("sqlalchemy", "SQLAlchemy"),
        ("requests", "Requests"),
        ("json", "JSON (built-in)"),
        ("uuid", "UUID (built-in)"),
        ("hashlib", "Hashlib (built-in)"),
        ("datetime", "DateTime (built-in)"),
        ("os", "OS (built-in)"),
    ]
    
    print("Testando dependências...")
    print()
    
    success_count = 0
    total_count = len(dependencies)
    
    for module, name in dependencies:
        if test_import(module, name):
            success_count += 1
    
    print()
    print("=" * 50)
    print(f"RESULTADO: {success_count}/{total_count} dependências OK")
    print("=" * 50)
    
    if success_count == total_count:
        print("🎉 Todas as dependências estão funcionando!")
        print("✅ Você pode executar o sistema admin.")
        return True
    else:
        print("❌ Algumas dependências estão faltando.")
        print("💡 Execute: install_dependencies.bat")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
