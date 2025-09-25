# 📧 Configuração do Sistema de E-mail Automático - PassLocation

## 🚀 Instalação e Configuração

### 1. Instalar Dependências Python
```bash
pip install -r requirements.txt
```

### 2. Configurar Credenciais de E-mail

#### Para Gmail (Recomendado):
1. **Ative a verificação em duas etapas** na sua conta Google
2. **Gere uma "Senha de App"**:
   - Acesse: https://myaccount.google.com/apppasswords
   - Selecione "Aplicativo" → "Outro (nome personalizado)"
   - Digite "PassLocation" como nome
   - Copie a senha gerada (16 caracteres)
3. **Configure o arquivo `email_config.py`**:
   ```python
   GMAIL_CONFIG = {
       "smtp_server": "smtp.gmail.com",
       "smtp_port": 587,
       "email_from": "seu_email@gmail.com",  # Seu e-mail Gmail
       "email_password": "sua_senha_de_app_aqui",  # Cole a senha aqui
       "email_to": "washingtonrocha.dev@gmail.com"  # E-mail de destino
   }
   ```

#### Para Outlook/Hotmail:
```python
OUTLOOK_CONFIG = {
    "smtp_server": "smtp-mail.outlook.com",
    "smtp_port": 587,
    "email_from": "seu_email@outlook.com",
    "email_password": "sua_senha",
    "email_to": "washingtonrocha.dev@gmail.com"
}
```

### 3. Executar o Sistema

#### Opção 1: Servidor Python (Recomendado)
```bash
python server.py
```
- Acesse: http://localhost:8000
- O sistema enviará e-mails automaticamente

#### Opção 2: Apenas Script de E-mail
```bash
python send_email.py '{"latitude": "-23.69126400", "longitude": "-46.63869440", ...}'
```

## 📋 Informações Enviadas no E-mail

O sistema enviará **TODAS** as seguintes informações automaticamente:

### 🌍 **Localização**
- ✅ Latitude (8 casas decimais)
- ✅ Longitude (8 casas decimais)
- ✅ Precisão em metros
- ✅ Qualidade da localização
- ✅ Altitude
- ✅ Direção (heading)
- ✅ Velocidade
- ✅ Método de localização

### 🗺️ **Links de Mapas**
- ✅ Google Maps com coordenadas
- ✅ Plus Codes com coordenadas

### 💻 **Dispositivo**
- ✅ IP Público
- ✅ Sistema Operacional
- ✅ Navegador
- ✅ Versão do navegador
- ✅ Idioma
- ✅ Fuso horário
- ✅ Resolução da tela

### 📷 **Foto Automática**
- ✅ Foto capturada automaticamente ao carregar a página
- ✅ Timestamp da foto
- ✅ Anexada ao e-mail

## 🔧 Funcionalidades Automáticas

### ✅ **Sem Intervenção do Usuário**
- Localização obtida automaticamente ao carregar a página
- Foto capturada automaticamente
- E-mail enviado automaticamente
- Sem abertura de cliente de e-mail

### ✅ **Configurações Silenciosas**
- Captura silenciosa (sem notificações)
- Envio automático configurável
- Intervalo de envio configurável

### ✅ **Sistema Robusto**
- Verificação de elementos DOM
- Tratamento de erros
- Logs detalhados
- Timeout de segurança

## 🛠️ Solução de Problemas

### Erro: "Authentication failed"
- Verifique se a senha de app está correta
- Confirme se a verificação em duas etapas está ativa

### Erro: "Connection refused"
- Verifique se o servidor Python está rodando
- Confirme se a porta 8000 está livre

### Erro: "No module named 'email_sender'"
- Execute: `pip install -r requirements.txt`
- Verifique se todos os arquivos Python estão no mesmo diretório

### Foto não capturada
- Verifique permissões da câmera no navegador
- Confirme se há câmeras disponíveis

## 📁 Estrutura de Arquivos

```
Pass-Location/
├── index.html
├── src/
│   ├── css/styles.css
│   └── js/script.js
├── email_sender.py          # Sistema de envio de e-mail
├── email_config.py          # Configurações de e-mail
├── send_email.py            # Script de envio
├── server.py               # Servidor Python
├── requirements.txt        # Dependências Python
└── README_EMAIL_SETUP.md  # Este arquivo
```

## 🎯 Como Usar

1. **Configure as credenciais** em `email_config.py`
2. **Execute o servidor**: `python server.py`
3. **Acesse**: http://localhost:8000
4. **Permita localização e câmera** quando solicitado
5. **O sistema enviará automaticamente** todas as informações por e-mail

## 🔒 Segurança

- ✅ Senhas de app são mais seguras que senhas normais
- ✅ Não armazena credenciais em texto plano
- ✅ Comunicação local (localhost)
- ✅ Timeout de segurança para scripts

---

**🎉 Sistema pronto para uso! Todas as informações serão enviadas automaticamente por e-mail sem intervenção do usuário.**
