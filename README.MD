# 🌐 PassLocation

Sistema completo para gerenciamento de links personalizados e coleta automática de dados de localização.

## 📋 Visão Geral

O PassLocation é uma plataforma que permite criar e gerenciar links personalizados que, quando acessados, coletam automaticamente dados de localização e informações do dispositivo do usuário. O sistema é composto por um painel administrativo e um servidor para processamento de links e coleta de dados.

## 🚀 Funcionalidades Principais

### ✅ **Painel Administrativo**
- **Login seguro** com autenticação
- **Dashboard** com estatísticas em tempo real
- **Menu lateral** organizado por categorias
- **Interface responsiva** e moderna

### ✅ **Gerenciamento de Projetos**
- **Criar projetos** com upload de arquivos HTML/CSS/JS
- **Links personalizáveis** com tokens únicos
- **Domínios customizados** opcionais
- **Ativação/desativação** de projetos

### ✅ **Sistema de Coleta Automática**
- **Coleta de localização GPS** precisa
- **Informações do dispositivo** completas
- **Captura de foto** automática
- **Envio automático** via API
- **Sem intervenção do usuário**

### ✅ **Gerenciamento de Usuários**
- **Usuários admin** e de serviço
- **Criação, edição e remoção** de usuários
- **Sistema de roles** personalizável
- **Controle de acesso** por funcionalidade

### ✅ **Sistema de Notificações**
- **E-mail automático** quando dados são coletados
- **WhatsApp** (configurável)
- **Notificações em tempo real** no painel
- **Múltiplos destinatários**

### ✅ **Links Públicos com Ngrok**
- **Links públicos automáticos** para qualquer projeto
- **Controle total** para iniciar/parar túneis
- **Status em tempo real** dos túneis ativos
- **Monitoramento inteligente** de status

## 📊 Dados Coletados

### 🌍 **Localização**
- Latitude (8 casas decimais)
- Longitude (8 casas decimais)
- Precisão em metros
- Qualidade da localização
- Altitude

### 📱 **Dispositivo**
- Tipo de dispositivo
- Sistema operacional
- Navegador
- Endereço IP
- User Agent completo

## 🛠️ Instalação e Configuração

### 1. Requisitos do Sistema
- Python 3.6+
- Pip (gerenciador de pacotes Python)
- Navegador moderno (Chrome, Firefox, Edge)

### 2. Instalação de Dependências
```bash
# Windows
install_dependencies.bat

# Linux/Mac
bash start_admin.sh
```

### 3. Configuração do E-mail
Siga as instruções detalhadas no arquivo [README_EMAIL_SETUP.md](README_EMAIL_SETUP.md) para configurar o sistema de notificações por e-mail.

### 4. Configuração do Ngrok (Opcional)
Para disponibilizar seus links na internet, configure o Ngrok seguindo as instruções em [README_NGROK.md](README_NGROK.md).

### 5. Iniciar o Sistema
```bash
# Iniciar o painel administrativo
start_admin.bat  # Windows
bash start_admin.sh  # Linux/Mac

# Iniciar o servidor de links
start_server.bat  # Windows
bash start_server.sh  # Linux/Mac
```

## 📚 Documentação Adicional

- [Painel Administrativo](README_ADMIN.md) - Detalhes sobre o painel de administração
- [Configuração de E-mail](README_EMAIL_SETUP.md) - Como configurar notificações por e-mail
- [Ngrok e Links Públicos](README_NGROK.md) - Como disponibilizar links na internet

## 🔒 Segurança

O sistema implementa diversas medidas de segurança:
- Autenticação segura para acesso ao painel
- Tokens criptografados para links
- Armazenamento seguro de senhas
- Proteção contra injeção SQL
- Limpeza automática de dados antigos

## 🧪 Testes

Para verificar se todas as dependências estão instaladas corretamente:
```bash
test_dependencies.bat
```

## 📁 Estrutura do Projeto

- `admin_app.py` - Aplicação principal do painel administrativo
- `admin_app_simple.py` - Versão simplificada do painel
- `server.py` - Servidor para processamento de links
- `email_sender.py` - Sistema de envio de e-mails
- `templates/` - Templates HTML para o painel e páginas
- `static/` - Arquivos estáticos (CSS, JS, imagens)
- `uploads/` - Diretório para uploads de arquivos
- `instance/` - Banco de dados SQLite

## 📄 Licença

Este projeto é proprietário e seu uso não autorizado é proibido.