#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PassLocation Admin Panel
Sistema administrativo para gerenciamento de links e coleta de dados
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import json
import uuid
import hashlib
from datetime import datetime, timedelta
import schedule
import threading
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
import sqlite3

# Configuração da aplicação
app = Flask(__name__)
app.config['SECRET_KEY'] = 'passlocation_admin_secret_key_2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///passlocation_admin.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Inicializar extensões
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Faça login para acessar esta página.'

# Criar pasta de uploads se não existir
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('templates', exist_ok=True)
os.makedirs('static/css', exist_ok=True)
os.makedirs('static/js', exist_ok=True)

# ==================== MODELOS DO BANCO DE DADOS ====================

class User(UserMixin, db.Model):
    """Modelo de usuário"""
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')  # admin, user, service
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.email}>'

class Project(db.Model):
    """Modelo de projeto"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    link_token = db.Column(db.String(32), unique=True, nullable=False)
    custom_domain = db.Column(db.String(100))  # Domínio personalizado opcional
    files = db.Column(db.Text)  # JSON com informações dos arquivos
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    creator = db.relationship('User', backref='projects')
    collections = db.relationship('Collection', backref='project', lazy=True, cascade='all, delete-orphan')
    clicks = db.relationship('Click', backref='project', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Project {self.name}>'

class Collection(db.Model):
    """Modelo de coleta de dados"""
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'), nullable=False)
    data = db.Column(db.Text, nullable=False)  # JSON com todos os dados coletados
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    referrer = db.Column(db.String(500))
    collected_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Collection {self.id} from Project {self.project_id}>'

class Click(db.Model):
    """Modelo de cliques nos links"""
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'), nullable=False)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    clicked_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Click {self.id} on Project {self.project_id}>'

class Notification(db.Model):
    """Modelo de notificações"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(20), nullable=False)  # email, whatsapp, both
    recipients = db.Column(db.Text)  # JSON com lista de destinatários
    sent_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')  # pending, sent, failed
    
    def __repr__(self):
        return f'<Notification {self.title}>'

# ==================== CONFIGURAÇÕES DE E-MAIL ====================

EMAIL_CONFIG = {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "email_from": "washingtonrocha.dev@gmail.com",
    "email_password": "thxhsxqrgcmjqdgb",
    "email_to": "washingtonrocha.dev@gmail.com"
}

# ==================== FUNÇÕES AUXILIARES ====================

def generate_link_token():
    """Gera token único para links"""
    return hashlib.md5(str(uuid.uuid4()).encode()).hexdigest()

def cleanup_old_data():
    """Remove dados antigos (mais de 3 dias)"""
    try:
        cutoff_date = datetime.utcnow() - timedelta(days=3)
        
        # Remover coletas antigas
        old_collections = Collection.query.filter(Collection.collected_at < cutoff_date).all()
        for collection in old_collections:
            db.session.delete(collection)
        
        # Remover cliques antigos
        old_clicks = Click.query.filter(Click.clicked_at < cutoff_date).all()
        for click in old_clicks:
            db.session.delete(click)
        
        db.session.commit()
        print(f"✅ Limpeza concluída: {len(old_collections)} coletas e {len(old_clicks)} cliques removidos")
        
    except Exception as e:
        print(f"❌ Erro na limpeza: {str(e)}")

def send_email_notification(recipients, subject, body):
    """Envia notificação por e-mail"""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_CONFIG['email_from']
        msg['To'] = ', '.join(recipients)
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'html', 'utf-8'))
        
        server = smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port'])
        server.starttls()
        server.login(EMAIL_CONFIG['email_from'], EMAIL_CONFIG['email_password'])
        
        text = msg.as_string()
        server.sendmail(EMAIL_CONFIG['email_from'], recipients, text)
        server.quit()
        
        return True
    except Exception as e:
        print(f"❌ Erro ao enviar e-mail: {str(e)}")
        return False

def send_whatsapp_notification(recipients, message):
    """Envia notificação via WhatsApp (usando API externa)"""
    try:
        # Aqui você pode integrar com API do WhatsApp Business
        # Por enquanto, apenas log
        print(f"📱 WhatsApp para {recipients}: {message}")
        return True
    except Exception as e:
        print(f"❌ Erro ao enviar WhatsApp: {str(e)}")
        return False

# ==================== ROTAS DE AUTENTICAÇÃO ====================

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password) and user.is_active:
            login_user(user)
            user.last_login = datetime.utcnow()
            db.session.commit()
            flash('Login realizado com sucesso!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Email ou senha inválidos!', 'error')
    
    return render_template('auth/login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logout realizado com sucesso!', 'info')
    return redirect(url_for('login'))

# ==================== ROTAS PRINCIPAIS ====================

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Estatísticas gerais
    total_projects = Project.query.count()
    total_collections = Collection.query.count()
    total_clicks = Click.query.count()
    
    # Coletas recentes (últimas 24h)
    recent_collections = Collection.query.filter(
        Collection.collected_at >= datetime.utcnow() - timedelta(hours=24)
    ).count()
    
    # Projetos mais ativos
    active_projects = db.session.query(
        Project.name, 
        db.func.count(Collection.id).label('collections')
    ).join(Collection).group_by(Project.id).order_by(
        db.func.count(Collection.id).desc()
    ).limit(5).all()
    
    # Coletas por hora (últimas 24h)
    collections_by_hour = db.session.query(
        db.func.strftime('%H', Collection.collected_at).label('hour'),
        db.func.count(Collection.id).label('count')
    ).filter(
        Collection.collected_at >= datetime.utcnow() - timedelta(hours=24)
    ).group_by('hour').all()
    
    stats = {
        'total_projects': total_projects,
        'total_collections': total_collections,
        'total_clicks': total_clicks,
        'recent_collections': recent_collections,
        'active_projects': active_projects,
        'collections_by_hour': collections_by_hour
    }
    
    return render_template('admin/dashboard.html', stats=stats)

# ==================== ROTAS DE PROJETOS ====================

@app.route('/projects')
@login_required
def projects():
    projects_list = Project.query.filter_by(created_by=current_user.id).all()
    return render_template('admin/projects.html', projects=projects_list)

@app.route('/projects/create', methods=['GET', 'POST'])
@login_required
def create_project():
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        custom_domain = request.form.get('custom_domain', '')
        
        # Gerar token único
        link_token = generate_link_token()
        
        # Criar projeto
        project = Project(
            name=name,
            description=description,
            link_token=link_token,
            custom_domain=custom_domain,
            created_by=current_user.id
        )
        
        db.session.add(project)
        db.session.commit()
        
        flash('Projeto criado com sucesso!', 'success')
        return redirect(url_for('projects'))
    
    return render_template('admin/create_project.html')

@app.route('/projects/<int:project_id>')
@login_required
def project_detail(project_id):
    project = Project.query.get_or_404(project_id)
    
    # Verificar se o usuário tem acesso ao projeto
    if project.created_by != current_user.id and current_user.role != 'admin':
        flash('Acesso negado!', 'error')
        return redirect(url_for('projects'))
    
    # Coletas recentes
    recent_collections = Collection.query.filter_by(project_id=project_id).order_by(
        Collection.collected_at.desc()
    ).limit(10).all()
    
    # Estatísticas do projeto
    total_collections = Collection.query.filter_by(project_id=project_id).count()
    total_clicks = Click.query.filter_by(project_id=project_id).count()
    
    return render_template('admin/project_detail.html', 
                         project=project, 
                         recent_collections=recent_collections,
                         total_collections=total_collections,
                         total_clicks=total_clicks)

# ==================== ROTAS DE LINKS ====================

@app.route('/links')
@login_required
def links():
    projects = Project.query.filter_by(created_by=current_user.id).all()
    return render_template('admin/links.html', projects=projects)

@app.route('/link/<token>')
def public_link(token):
    """Link público que injeta o script de coleta"""
    project = Project.query.filter_by(link_token=token, is_active=True).first()
    
    if not project:
        return "Link não encontrado ou inativo", 404
    
    # Registrar clique
    click = Click(
        project_id=project.id,
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent')
    )
    db.session.add(click)
    db.session.commit()
    
    # Carregar arquivos do projeto
    files = json.loads(project.files) if project.files else {}
    
    # Se há arquivos HTML, servir o principal
    if 'index.html' in files:
        return send_file(files['index.html'])
    
    # Senão, servir página padrão com script injetado
    return render_template('public/link.html', project=project, token=token)

# ==================== API PARA COLETA DE DADOS ====================

@app.route('/api/collect', methods=['POST'])
def api_collect():
    """API para receber dados coletados"""
    try:
        data = request.get_json()
        token = data.get('token')
        
        if not token:
            return jsonify({'error': 'Token não fornecido'}), 400
        
        project = Project.query.filter_by(link_token=token, is_active=True).first()
        if not project:
            return jsonify({'error': 'Projeto não encontrado'}), 404
        
        # Criar coleta
        collection = Collection(
            project_id=project.id,
            data=json.dumps(data),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent'),
            referrer=request.headers.get('Referer')
        )
        
        db.session.add(collection)
        db.session.commit()
        
        # Enviar notificação se configurado
        send_collection_notification(project, data)
        
        return jsonify({'success': True, 'message': 'Dados coletados com sucesso'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def send_collection_notification(project, data):
    """Envia notificação quando dados são coletados"""
    try:
        # Buscar configurações de notificação do projeto
        # Por enquanto, notificação simples
        
        subject = f"📊 Nova coleta - {project.name}"
        body = f"""
        <h2>Nova coleta de dados</h2>
        <p><strong>Projeto:</strong> {project.name}</p>
        <p><strong>Data:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
        <p><strong>IP:</strong> {data.get('ip_address', 'N/A')}</p>
        <p><strong>Dispositivo:</strong> {data.get('os', 'N/A')} - {data.get('browser', 'N/A')}</p>
        <p><strong>Localização:</strong> {data.get('latitude', 'N/A')}, {data.get('longitude', 'N/A')}</p>
        """
        
        # Enviar e-mail
        send_email_notification([EMAIL_CONFIG['email_to']], subject, body)
        
    except Exception as e:
        print(f"Erro ao enviar notificação: {str(e)}")

# ==================== ROTAS DE USUÁRIOS ====================

@app.route('/users')
@login_required
def users():
    if current_user.role != 'admin':
        flash('Acesso negado!', 'error')
        return redirect(url_for('dashboard'))
    
    users_list = User.query.all()
    return render_template('admin/users.html', users=users_list)

@app.route('/users/create', methods=['GET', 'POST'])
@login_required
def create_user():
    if current_user.role != 'admin':
        flash('Acesso negado!', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        
        # Verificar se email já existe
        if User.query.filter_by(email=email).first():
            flash('Email já cadastrado!', 'error')
            return render_template('admin/create_user.html')
        
        user = User(name=name, email=email, role=role)
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Usuário criado com sucesso!', 'success')
        return redirect(url_for('users'))
    
    return render_template('admin/create_user.html')

# ==================== INICIALIZAÇÃO ====================

def create_default_users():
    """Cria usuários padrão se não existirem"""
    if not User.query.first():
        # Admin
        admin = User(
            name='Administrador',
            email='washingtonrocha.dev@gmail.com',
            role='admin'
        )
        admin.set_password('94895255Rc@#')
        
        # Usuário de serviço
        service = User(
            name='Usuário de Serviço',
            email='service@passlocation.com',
            role='service'
        )
        service.set_password('service123')
        
        db.session.add(admin)
        db.session.add(service)
        db.session.commit()
        
        print("✅ Usuários padrão criados!")

def start_cleanup_scheduler():
    """Inicia o agendador de limpeza"""
    def run_scheduler():
        while True:
            schedule.run_pending()
            time.sleep(3600)  # Verificar a cada hora
    
    # Agendar limpeza diária às 2h da manhã
    schedule.every().day.at("02:00").do(cleanup_old_data)
    
    # Iniciar thread do agendador
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    print("✅ Agendador de limpeza iniciado!")

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_default_users()
        start_cleanup_scheduler()
    
    print("🚀 PassLocation Admin Panel iniciado!")
    print("📧 E-mail: washingtonrocha.dev@gmail.com")
    print("🔑 Senha: 94895255Rc@#")
    print("🌐 Acesse: http://localhost:5000")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
