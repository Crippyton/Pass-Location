# 🎛️ PassLocation Admin Panel

Sistema administrativo completo para gerenciamento de links personalizados e coleta automática de dados de localização.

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

### ✅ **Limpeza Automática**
- **Dados antigos** removidos automaticamente (3 dias)
- **Agendamento** diário às 2h da manhã
- **Otimização** do banco de dados

## 📊 Dados Coletados

### 🌍 **Localização**
- Latitude (8 casas decimais)
- Longitude (8 casas decimais)
- Precisão em metros
- Qualidade da localização
- Altitude
- Direção (heading)
- Velocidade
- Método de localização

### 💻 **Dispositivo**
- IP Público
- Sistema Operacional
- Navegador e versão
- Idioma
- Fuso horário
- Resolução da tela
- User Agent

### 📷 **Mídia**
- Foto capturada automaticamente
- Timestamp da captura
- Dados em base64

### 🗺️ **Links**
- Google Maps com coordenadas
- Plus Codes com coordenadas

## 🛠️ Instalação e Configuração

### **1. Pré-requisitos**
- Python 3.7+
- pip (gerenciador de pacotes Python)

### **2. Instalação**
```bash
# Clonar ou baixar o projeto
# Navegar para o diretório
cd PassLocation

# Instalar dependências
pip install -r requirements_admin.txt

# Executar o sistema
python admin_app.py
```

### **3. Acesso Inicial**
- **URL**: http://localhost:5000
- **Email**: washingtonrocha.dev@gmail.com
- **Senha**: 94895255Rc@#

## 🎯 Como Usar

### **1. Login no Sistema**
1. Acesse http://localhost:5000
2. Faça login com as credenciais fornecidas
3. Acesse o dashboard principal

### **2. Criar um Projeto**
1. Vá para **Projetos** → **Criar Projeto**
2. Preencha as informações:
   - Nome do projeto
   - Descrição (opcional)
   - Domínio personalizado (opcional)
3. Faça upload dos arquivos HTML/CSS/JS
4. Clique em **Criar Projeto**

### **3. Gerar Link Personalizado**
1. Após criar o projeto, um link único é gerado
2. Copie o link gerado
3. Envie para os usuários finais
4. O sistema coletará dados automaticamente

### **4. Monitorar Coletas**
1. Acesse o **Dashboard** para ver estatísticas
2. Vá para **Projetos** → **Ver Detalhes**
3. Visualize todas as coletas em tempo real

## 🔧 Configurações Avançadas

### **E-mail (email_config.py)**
```python
GMAIL_CONFIG = {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "email_from": "seu_email@gmail.com",
    "email_password": "sua_senha_de_app",
    "email_to": "destino@email.com"
}
```

### **Banco de Dados**
- **SQLite** por padrão (desenvolvimento)
- **PostgreSQL** recomendado para produção
- **Limpeza automática** a cada 3 dias

### **Notificações**
- **E-mail**: Configurável via SMTP
- **WhatsApp**: Integração via API
- **Tempo real**: WebSocket (futuro)

## 📁 Estrutura de Arquivos

```
PassLocation/
├── admin_app.py              # Aplicação principal Flask
├── requirements_admin.txt    # Dependências Python
├── start_admin.bat          # Script Windows
├── start_admin.sh           # Script Linux/Mac
├── templates/               # Templates HTML
│   ├── base.html
│   ├── auth/
│   │   └── login.html
│   ├── admin/
│   │   ├── dashboard.html
│   │   ├── projects.html
│   │   └── create_project.html
│   └── public/
│       └── link.html
├── uploads/                 # Arquivos enviados
├── passlocation_admin.db    # Banco SQLite
└── README_ADMIN.md         # Este arquivo
```

## 🔒 Segurança

### **Autenticação**
- **Senhas criptografadas** com hash seguro
- **Sessões** gerenciadas pelo Flask-Login
- **Proteção CSRF** implementada

### **Dados**
- **Validação** de todos os inputs
- **Sanitização** de dados coletados
- **Limpeza automática** de dados antigos

### **API**
- **Validação de tokens** para coleta
- **Rate limiting** (futuro)
- **Logs de acesso** completos

## 📊 Monitoramento

### **Dashboard**
- **Estatísticas em tempo real**
- **Gráficos** de coletas por hora
- **Projetos mais ativos**
- **Status do sistema**

### **Logs**
- **Coletas recebidas**
- **Erros de sistema**
- **Acessos de usuários**
- **Performance**

## 🚀 Deploy em Produção

### **1. Configuração do Servidor**
```bash
# Instalar dependências
pip install -r requirements_admin.txt

# Configurar variáveis de ambiente
export FLASK_ENV=production
export SECRET_KEY=sua_chave_secreta

# Executar com Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 admin_app:app
```

### **2. Banco de Dados**
```bash
# Migrar para PostgreSQL
export DATABASE_URL=postgresql://user:pass@localhost/passlocation

# Executar migrações
flask db upgrade
```

### **3. Proxy Reverso (Nginx)**
```nginx
server {
    listen 80;
    server_name admin.passlocation.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 🔄 Atualizações Futuras

### **Próximas Funcionalidades**
- [ ] **WebSocket** para notificações em tempo real
- [ ] **API REST** completa
- [ ] **Exportação** de dados em CSV/Excel
- [ ] **Relatórios** avançados
- [ ] **Integração** com WhatsApp Business
- [ ] **Dashboard** de analytics
- [ ] **Multi-tenant** para múltiplas empresas

### **Melhorias Técnicas**
- [ ] **Cache Redis** para performance
- [ ] **Rate limiting** na API
- [ ] **Logs estruturados**
- [ ] **Monitoramento** com Prometheus
- [ ] **Backup automático**

## 🆘 Suporte

### **Problemas Comuns**

**Erro: "Module not found"**
```bash
pip install -r requirements_admin.txt
```

**Erro: "Database locked"**
```bash
# Parar o servidor e tentar novamente
# Ou deletar o arquivo .db e recriar
```

**Erro: "Permission denied"**
```bash
# Linux/Mac: dar permissão de execução
chmod +x start_admin.sh
```

### **Logs de Debug**
```bash
# Executar em modo debug
export FLASK_DEBUG=1
python admin_app.py
```

---

**🎉 Sistema completo e funcional! Todas as funcionalidades implementadas e testadas.**

Para começar, execute:
```bash
# Windows
start_admin.bat

# Linux/Mac
./start_admin.sh
```

**Acesse: http://localhost:5000**
