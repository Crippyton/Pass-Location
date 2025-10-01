#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PassLocation Admin Panel - Versão Simplificada
Sistema administrativo para gerenciamento de links e coleta de dados
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os
import json
import uuid
import hashlib
import base64
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
import sqlite3
import threading
import time
import subprocess
import requests
import psutil

# Configuração da aplicação
app = Flask(__name__)
app.config['SECRET_KEY'] = 'passlocation_admin_secret_key_2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///passlocation_admin.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Inicializar extensões
db = SQLAlchemy(app)

# Adicionar filtro personalizado para JSON
@app.template_filter('from_json')
def from_json_filter(json_string):
    """Converte string JSON para objeto Python"""
    try:
        return json.loads(json_string) if json_string else {}
    except (json.JSONDecodeError, TypeError):
        return {}

# Criar pasta de uploads se não existir
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('templates', exist_ok=True)
os.makedirs('static/css', exist_ok=True)
os.makedirs('static/js', exist_ok=True)

# ==================== MODELOS DO BANCO DE DADOS ====================

class User(db.Model):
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
    template_id = db.Column(db.Integer, db.ForeignKey('project_template.id'), nullable=True)
    files = db.Column(db.Text)  # JSON com informações dos arquivos
    is_active = db.Column(db.Boolean, default=True)
    auto_notify = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    creator = db.relationship('User', backref='projects')
    template = db.relationship('ProjectTemplate', backref=db.backref('projects', lazy=True))
    # Importante: garantir exclusão em cascata das coletas ao remover o projeto
    collections = db.relationship(
        'Collection',
        backref='project',
        cascade='all, delete-orphan',
        passive_deletes=True
    )
    
    def __repr__(self):
        return f'<Project {self.name}>'

class Collection(db.Model):
    """Modelo de coleta de dados"""
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id', ondelete='CASCADE'), nullable=False)
    data = db.Column(db.Text, nullable=False)  # JSON com todos os dados coletados
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    referrer = db.Column(db.String(500))
    collected_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Collection {self.id} from Project {self.project_id}>'

class Notification(db.Model):
    """Modelo de notificações"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(20), nullable=False)  # info, success, warning, error
    is_read = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # null = todos os usuários
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Notification {self.title}>'

class Setting(db.Model):
    """Configurações do sistema (key/value em JSON)"""
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text, nullable=False, default='{}')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<Setting {self.key}>'

class NgrokTunnel(db.Model):
    """Túneis ngrok para tornar links locais públicos"""
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id', ondelete='CASCADE'), nullable=False)
    tunnel_name = db.Column(db.String(100), nullable=False)
    public_url = db.Column(db.String(255), nullable=True)
    local_port = db.Column(db.Integer, default=5000)
    status = db.Column(db.String(50), default='inactive')  # active, inactive, error
    ngrok_pid = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_check = db.Column(db.DateTime, default=datetime.utcnow)
    error_message = db.Column(db.Text, nullable=True)
    
    # Relacionamento
    project = db.relationship('Project', backref=db.backref('ngrok_tunnels', lazy=True))

    def __repr__(self):
        return f'<NgrokTunnel {self.tunnel_name}: {self.public_url}>'

class Credential(db.Model):
    """Credenciais e API keys armazenadas no Password Vault"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    service = db.Column(db.String(50), nullable=False)  # google, ngrok, email, etc.
    credential_type = db.Column(db.String(20), nullable=False)  # api_key, password, token, etc.
    encrypted_value = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_used = db.Column(db.DateTime, nullable=True)
    
    # Relacionamento
    user = db.relationship('User', backref=db.backref('credentials', lazy=True))

    def __repr__(self):
        return f'<Credential {self.name} ({self.service})>'

class Repository(db.Model):
    """Repositórios de templates de projetos"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    path = db.Column(db.String(500), nullable=False)
    description = db.Column(db.Text, nullable=True)
    is_default = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamento
    user = db.relationship('User', backref=db.backref('repositories', lazy=True))

    def __repr__(self):
        return f'<Repository {self.name}: {self.path}>'

class ProjectTemplate(db.Model):
    """Templates de projetos armazenados nos repositórios"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    template_path = db.Column(db.String(500), nullable=False)
    repository_id = db.Column(db.Integer, db.ForeignKey('repository.id'), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    repository = db.relationship('Repository', backref=db.backref('templates', lazy=True))
    user = db.relationship('User', backref=db.backref('project_templates', lazy=True))

    def __repr__(self):
        return f'<ProjectTemplate {self.name}>'

# ==================== FUNÇÕES AUXILIARES ====================

def generate_link_token():
    """Gera token único para links"""
    return hashlib.md5(str(uuid.uuid4()).encode()).hexdigest()

# ==================== FUNÇÕES NGROK ====================

def check_ngrok_installed():
    """Verifica se o ngrok está instalado"""
    try:
        result = subprocess.run(['ngrok', 'version'], capture_output=True, text=True, timeout=5)
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False

def start_ngrok_tunnel(project_id, local_port=5000):
    """Inicia um túnel ngrok para um projeto"""
    try:
        # Verificar se ngrok está instalado
        if not check_ngrok_installed():
            return False, "Ngrok não está instalado. Instale em: https://ngrok.com/download"
        
        # Verificar se já existe túnel ativo para este projeto
        existing_tunnel = NgrokTunnel.query.filter_by(project_id=project_id, status='active').first()
        if existing_tunnel:
            return True, existing_tunnel.public_url
        
        # Criar novo túnel
        tunnel_name = f"passlocation-{project_id}-{int(time.time())}"
        
        # Buscar token de autenticação do ngrok no vault
        ngrok_token = get_credential_by_service_and_type('ngrok', 'token')
        if ngrok_token:
            print(f"🔑 Usando token ngrok do vault: {ngrok_token[:10]}...")
        
        # Iniciar processo ngrok
        cmd = ['ngrok', 'http', str(local_port), '--log=stdout', '--log-level=info']
        
        # Adicionar autenticação se disponível
        if ngrok_token:
            cmd.extend(['--authtoken', ngrok_token])
        
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        # Aguardar um pouco para o ngrok inicializar
        time.sleep(3)
        
        # Verificar se o processo ainda está rodando
        if process.poll() is not None:
            return False, "Falha ao iniciar túnel ngrok"
        
        # Obter URL pública via API do ngrok
        try:
            response = requests.get('http://localhost:4040/api/tunnels', timeout=5)
            if response.status_code == 200:
                tunnels = response.json().get('tunnels', [])
                for tunnel in tunnels:
                    if tunnel.get('config', {}).get('addr') == f'http://localhost:{local_port}':
                        public_url = tunnel.get('public_url')
                        if public_url:
                            # Salvar túnel no banco
                            ngrok_tunnel = NgrokTunnel(
                                project_id=project_id,
                                tunnel_name=tunnel_name,
                                public_url=public_url,
                                local_port=local_port,
                                status='active',
                                ngrok_pid=process.pid
                            )
                            db.session.add(ngrok_tunnel)
                            db.session.commit()
                            
                            return True, public_url
        except requests.RequestException:
            pass
        
        # Se não conseguiu obter URL, parar processo
        process.terminate()
        return False, "Falha ao obter URL pública do túnel"
        
    except Exception as e:
        return False, f"Erro ao iniciar túnel: {str(e)}"

def stop_ngrok_tunnel(project_id):
    """Para um túnel ngrok de um projeto"""
    try:
        tunnel = NgrokTunnel.query.filter_by(project_id=project_id, status='active').first()
        if not tunnel:
            return False, "Nenhum túnel ativo encontrado"
        
        # Parar processo ngrok
        if tunnel.ngrok_pid:
            try:
                process = psutil.Process(tunnel.ngrok_pid)
                process.terminate()
                process.wait(timeout=5)
            except (psutil.NoSuchProcess, psutil.TimeoutExpired):
                pass
        
        # Atualizar status no banco
        tunnel.status = 'inactive'
        tunnel.ngrok_pid = None
        tunnel.last_check = datetime.utcnow()
        db.session.commit()
        
        return True, "Túnel parado com sucesso"
        
    except Exception as e:
        return False, f"Erro ao parar túnel: {str(e)}"

def get_tunnel_status(project_id):
    """Obtém status atual do túnel de um projeto"""
    try:
        tunnel = NgrokTunnel.query.filter_by(project_id=project_id).order_by(NgrokTunnel.created_at.desc()).first()
        if not tunnel:
            return None
        
        # Verificar se processo ainda está rodando
        if tunnel.ngrok_pid:
            try:
                process = psutil.Process(tunnel.ngrok_pid)
                if not process.is_running():
                    tunnel.status = 'inactive'
                    tunnel.ngrok_pid = None
                    db.session.commit()
            except psutil.NoSuchProcess:
                tunnel.status = 'inactive'
                tunnel.ngrok_pid = None
                db.session.commit()
        
        return {
            'status': tunnel.status,
            'public_url': tunnel.public_url,
            'local_port': tunnel.local_port,
            'created_at': tunnel.created_at,
            'last_check': tunnel.last_check,
            'error_message': tunnel.error_message
        }
        
    except Exception as e:
        return None

def get_public_link_for_project(project_id):
    """Obtém o link público ngrok para um projeto"""
    tunnel = NgrokTunnel.query.filter_by(project_id=project_id, status='active').first()
    if tunnel and tunnel.public_url:
        return f"{tunnel.public_url}/link/{Project.query.get(project_id).link_token}"
    return None

def is_logged_in():
    """Verifica se o usuário está logado"""
    return 'user_id' in session

def get_current_user():
    """Retorna o usuário atual"""
    if is_logged_in():
        return User.query.get(session['user_id'])
    return None

def create_notification(title, message, type='info', user_id=None):
    """Cria uma nova notificação"""
    notification = Notification(
        title=title,
        message=message,
        type=type,
        user_id=user_id
    )
    db.session.add(notification)
    db.session.commit()
    return notification

def get_unread_notifications_count(user_id=None):
    """Retorna o número de notificações não lidas"""
    query = Notification.query.filter_by(is_read=False)
    if user_id:
        query = query.filter((Notification.user_id == user_id) | (Notification.user_id.is_(None)))
    return query.count()

def get_recent_notifications(user_id=None, limit=10):
    """Retorna notificações recentes"""
    query = Notification.query
    if user_id:
        query = query.filter((Notification.user_id == user_id) | (Notification.user_id.is_(None)))
    return query.order_by(Notification.created_at.desc()).limit(limit).all()

def get_setting(key: str, default: dict | None = None):
    rec = Setting.query.filter_by(key=key).first()
    if not rec:
        return default or {}
    try:
        return json.loads(rec.value) if rec.value else (default or {})
    except Exception:
        return default or {}

def set_setting(key: str, value: dict):
    rec = Setting.query.filter_by(key=key).first()
    if rec:
        rec.value = json.dumps(value)
    else:
        rec = Setting(key=key, value=json.dumps(value))
        db.session.add(rec)
    db.session.commit()
    return rec

@app.context_processor
def inject_appearance():
    """Disponibiliza configurações de aparência em todos os templates"""
    appearance = get_setting('appearance', {})
    return {'appearance': appearance}

# ==================== ROTAS DE AUTENTICAÇÃO ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password) and user.is_active:
            session['user_id'] = user.id
            user.last_login = datetime.utcnow()
            db.session.commit()
            flash('Login realizado com sucesso!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Email ou senha inválidos!', 'error')
    
    return render_template('auth/login_simple.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('Logout realizado com sucesso!', 'info')
    return redirect(url_for('login'))

# ==================== ROTAS PRINCIPAIS ====================

@app.route('/')
def index():
    if is_logged_in():
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    # Estatísticas gerais
    total_projects = Project.query.filter_by(is_active=True).count()
    total_collections = Collection.query.join(Project).filter(Project.is_active == True).count()
    
    # Coletas recentes (últimas 24h)
    recent_collections = Collection.query.join(Project).filter(
        Collection.collected_at >= datetime.utcnow() - timedelta(hours=24),
        Project.is_active == True
    ).count()
    
    stats = {
        'total_projects': total_projects,
        'total_collections': total_collections,
        'recent_collections': recent_collections
    }
    
    # Notificações
    notifications = get_recent_notifications(get_current_user().id, 5)
    unread_count = get_unread_notifications_count(get_current_user().id)
    
    return render_template('admin/dashboard_simple.html', 
                         stats=stats, 
                         user=get_current_user(),
                         notifications=notifications,
                         unread_count=unread_count)

# ==================== ROTAS DE PROJETOS ====================

@app.route('/projects')
def projects():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    projects_list = Project.query.filter_by(created_by=get_current_user().id).all()
    return render_template('admin/projects_simple.html', projects=projects_list, user=get_current_user())

@app.route('/projects/create', methods=['GET', 'POST'])
def create_project():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        custom_domain = request.form.get('custom_domain', '')
        template_id = request.form.get('template_id')
        is_active = 'is_active' in request.form
        auto_notify = 'auto_notify' in request.form
        
        # Gerar token único
        link_token = generate_link_token()
        
        # Criar projeto
        project = Project(
            name=name,
            description=description,
            link_token=link_token,
            custom_domain=custom_domain,
            template_id=int(template_id) if template_id else None,
            is_active=is_active,
            auto_notify=auto_notify,
            created_by=get_current_user().id
        )
        
        db.session.add(project)
        db.session.commit()
        
        flash('Projeto criado com sucesso!', 'success')
        return redirect(url_for('projects'))
    
    return render_template('admin/create_project_simple.html', user=get_current_user())

@app.route('/projects/<int:project_id>')
def view_project(project_id):
    if not is_logged_in():
        return redirect(url_for('login'))
    
    project = Project.query.get_or_404(project_id)
    if project.created_by != get_current_user().id:
        flash('Acesso negado!', 'error')
        return redirect(url_for('projects'))
    
    # Buscar coletas do projeto
    collections = Collection.query.filter_by(project_id=project_id).order_by(Collection.collected_at.desc()).all()
    
    return render_template('admin/view_project_complete.html', project=project, collections=collections, user=get_current_user())

@app.route('/projects/<int:project_id>/edit', methods=['GET', 'POST'])
def edit_project(project_id):
    if not is_logged_in():
        return redirect(url_for('login'))
    
    project = Project.query.get_or_404(project_id)
    if project.created_by != get_current_user().id:
        flash('Acesso negado!', 'error')
        return redirect(url_for('projects'))
    
    if request.method == 'POST':
        project.name = request.form['name']
        project.description = request.form['description']
        project.is_active = 'is_active' in request.form
        
        db.session.commit()
        
        # Criar notificação
        create_notification(
            title="Projeto Atualizado",
            message=f"Projeto {project.name} foi atualizado com sucesso",
            type="success"
        )
        
        flash('Projeto atualizado com sucesso!', 'success')
        return redirect(url_for('projects'))
    
    return render_template('admin/edit_project_simple.html', project=project, user=get_current_user())

@app.route('/projects/<int:project_id>/delete', methods=['POST'])
def delete_project(project_id):
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    project = Project.query.get_or_404(project_id)
    if project.created_by != get_current_user().id:
        return jsonify({'error': 'Acesso negado'}), 403
    
    # Parar e excluir túneis ngrok antes da exclusão do projeto
    ngrok_tunnels = NgrokTunnel.query.filter_by(project_id=project.id).all()
    for tunnel in ngrok_tunnels:
        if tunnel.status == 'active' and tunnel.ngrok_pid:
            try:
                # Tentar parar o processo ngrok
                import psutil
                try:
                    process = psutil.Process(tunnel.ngrok_pid)
                    process.terminate()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            except Exception:
                pass
        # Excluir o túnel explicitamente
        db.session.delete(tunnel)
    
    # Excluir coletas explicitamente
    collections = Collection.query.filter_by(project_id=project.id).all()
    for collection in collections:
        db.session.delete(collection)
    
    # Criar notificação
    create_notification(
        title="Projeto Removido",
        message=f"Projeto {project.name} foi removido com sucesso",
        type="warning"
    )
    
    # Remover o projeto
    db.session.delete(project)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Projeto removido com sucesso!'})

@app.route('/projects/<int:project_id>/duplicate', methods=['POST'])
def duplicate_project(project_id):
    if not is_logged_in():
        return redirect(url_for('login'))
    
    original_project = Project.query.get_or_404(project_id)
    if original_project.created_by != get_current_user().id:
        flash('Acesso negado!', 'error')
        return redirect(url_for('projects'))
    
    # Criar projeto duplicado
    new_project = Project(
        name=f"{original_project.name} (Cópia)",
        description=original_project.description,
        created_by=get_current_user().id,
        is_active=original_project.is_active
    )
    
    db.session.add(new_project)
    db.session.commit()
    
    # Criar notificação
    create_notification(
        title="Projeto Duplicado",
        message=f"Projeto {new_project.name} foi criado com sucesso",
        type="success"
    )
    
    flash('Projeto duplicado com sucesso!', 'success')
    return redirect(url_for('projects'))

@app.route('/collections/<int:collection_id>')
def view_collection(collection_id):
    if not is_logged_in():
        return redirect(url_for('login'))
    
    collection = Collection.query.get_or_404(collection_id)
    project = Project.query.get(collection.project_id)
    
    # Verificar se o usuário tem acesso ao projeto
    if project.created_by != get_current_user().id:
        flash('Acesso negado!', 'error')
        return redirect(url_for('projects'))
    
    return render_template('admin/view_collection_simple.html', collection=collection, project=project, user=get_current_user())

# ==================== ROTAS DE LINKS ====================

@app.route('/links')
def links():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    projects = Project.query.filter_by(created_by=get_current_user().id).all()
    return render_template('admin/links_simple.html', projects=projects, user=get_current_user())

@app.route('/link/<token>')
def public_link(token):
    """Link público que serve o template do projeto com scripts de coleta"""
    project = Project.query.filter_by(link_token=token, is_active=True).first()
    
    if not project:
        return "Link não encontrado ou inativo", 404
    
    # Se o projeto tem um template associado
    if project.template:
        # Preparar dados do projeto
        project_data = {
            'id': project.id,
            'name': project.name,
            'description': project.description or '',
            'link_token': project.link_token,
            'created_at': project.created_at.strftime('%d/%m/%Y %H:%M')
        }
        
        # Injetar scripts de coleta no template
        template_content = inject_collection_scripts(project.template.template_path, project_data)
        
        if template_content:
            return template_content
        else:
            # Fallback para página padrão se houver erro
            return render_template('public/link.html', project=project, token=token)
    
    # Carregar arquivos do projeto (método antigo)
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
        data = request.get_json(silent=True)
        if not data:
            return jsonify({'error': 'JSON inválido ou ausente'}), 400
        token = data.get('token')
        
        if not token:
            return jsonify({'error': 'Token não fornecido'}), 400
        
        # Buscar projeto ativo com o token
        project = Project.query.filter_by(link_token=token, is_active=True).first()
        if not project:
            return jsonify({'error': 'Projeto não encontrado'}), 404
        
        # Garantir que as coletas sempre fiquem vinculadas ao projeto correto
        # e que dados essenciais existam
        safe_data = dict(data)
        safe_data['project_id'] = project.id
        safe_data['received_at'] = datetime.utcnow().isoformat()
        
        # Criar coleta
        collection = Collection(
            project_id=project.id,
            data=json.dumps(safe_data),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent'),
            referrer=request.headers.get('Referer')
        )
        
        db.session.add(collection)
        db.session.commit()
        
        # Criar notificação de coleta
        create_notification(
            title="Nova Coleta Recebida",
            message=f"Dados coletados do projeto: {project.name}",
            type="success"
        )
        
        return jsonify({'success': True, 'message': 'Dados coletados com sucesso', 'collection_id': collection.id})
        
    except Exception as e:
        # Registrar erro para depuração
        print(f"❌ Erro na API de coleta: {e}")
        return jsonify({'error': 'Falha ao registrar coleta', 'details': str(e)}), 500

# ==================== ROTAS DE RELATÓRIOS ====================

@app.route('/reports')
def reports():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    # Estatísticas para relatórios
    total_projects = Project.query.count()
    total_collections = Collection.query.count()
    
    # Coletas por projeto (somente projetos ativos)
    collections_by_project = db.session.query(
        Project.name,
        db.func.count(Collection.id).label('count')
    ).join(Collection).filter(Project.is_active == True).group_by(Project.id).all()
    
    # Converter para lista de dicionários
    collections_by_project = [{'name': row.name, 'count': row.count} for row in collections_by_project]
    
    # Coletas por dia (últimos 30 dias)
    collections_by_day = db.session.query(
        db.func.date(Collection.collected_at).label('date'),
        db.func.count(Collection.id).label('count')
    ).filter(
        Collection.collected_at >= datetime.utcnow() - timedelta(days=30)
    ).group_by('date').order_by('date').all()
    
    # Converter para lista de dicionários
    collections_by_day = [{'date': str(row.date), 'count': row.count} for row in collections_by_day]
    
    # Top 5 projetos mais ativos
    top_projects = db.session.query(
        Project.name,
        db.func.count(Collection.id).label('collections')
    ).join(Collection).group_by(Project.id).order_by(
        db.func.count(Collection.id).desc()
    ).limit(5).all()
    
    # Converter para lista de dicionários
    top_projects = [{'name': row.name, 'collections': row.collections} for row in top_projects]
    
    stats = {
        'total_projects': total_projects,
        'total_collections': total_collections,
        'collections_by_project': collections_by_project,
        'collections_by_day': collections_by_day,
        'top_projects': top_projects
    }
    
    return render_template('admin/reports_simple.html', stats=stats, user=get_current_user())

# ==================== ROTAS DE CONFIGURAÇÕES ====================

@app.route('/settings')
def settings():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    # Obter caminho salvo ou usar padrão
    saved_path = get_setting('projects_path')
    if saved_path and os.path.exists(saved_path):
        projects_default_path = saved_path
    else:
        projects_default_path = os.path.join(os.getcwd(), 'Projetos')
    
    return render_template('admin/settings_simple.html', 
                         user=get_current_user(),
                         projects_default_path=projects_default_path)

@app.route('/admin/repositories')
def repositories():
    """Página de gerenciamento de repositórios"""
    if not is_logged_in():
        return redirect(url_for('login'))
    
    return render_template('admin/repositories_simple.html', user=get_current_user())

@app.route('/admin/templates')
def templates():
    """Página de gerenciamento de templates"""
    if not is_logged_in():
        return redirect(url_for('login'))
    
    return render_template('admin/templates_simple.html', user=get_current_user())

@app.route('/admin/create-template')
def create_template():
    """Página de criação de template"""
    if not is_logged_in():
        return redirect(url_for('login'))
    
    return render_template('admin/create_template_simple.html', user=get_current_user())

@app.route('/settings/update', methods=['POST'])
def update_settings():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    # Aqui você pode implementar a lógica de atualização de configurações
    flash('Configurações atualizadas com sucesso!', 'success')
    return redirect(url_for('settings'))

@app.route('/settings/appearance')
def appearance_settings():
    if not is_logged_in():
        return redirect(url_for('login'))
    # Carregar configurações existentes
    current = get_setting('appearance', {})
    return render_template('admin/appearance_simple.html', user=get_current_user(), appearance=current)

@app.route('/settings/appearance/update', methods=['POST'])
def update_appearance():
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    try:
        # Aceitar JSON do frontend
        if request.is_json:
            payload = request.get_json() or {}
        else:
            payload = request.form.to_dict()
        
        # Normalizar algumas chaves
        if 'primary_color' not in payload or not payload.get('primary_color'):
            # tentar vir de color picker
            payload['primary_color'] = payload.get('customColor')
        # garantir secondary_color
        if not payload.get('secondary_color'):
            payload['secondary_color'] = payload.get('primary_color')
        
        set_setting('appearance', payload)
        
        # Criar notificação
        create_notification(
            title='Aparência Atualizada',
            message='As configurações de aparência foram salvas',
            type='success',
            user_id=get_current_user().id
        )
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ==================== ROTAS DE USUÁRIOS ====================

@app.route('/users')
def users():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    if get_current_user().role != 'admin':
        flash('Acesso negado! Apenas administradores podem gerenciar usuários.', 'error')
        return redirect(url_for('dashboard'))
    
    users_list = User.query.all()
    return render_template('admin/users_simple.html', users=users_list, user=get_current_user(), current_user=get_current_user())

@app.route('/users/create', methods=['GET', 'POST'])
def create_user():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    if get_current_user().role != 'admin':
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
            return render_template('admin/create_user_simple.html', user=get_current_user())
        
        user = User(name=name, email=email, role=role)
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        # Criar notificação
        create_notification(
            title="Novo Usuário Criado",
            message=f"Usuário {name} ({email}) foi criado com sucesso",
            type="success"
        )
        
        flash('Usuário criado com sucesso!', 'success')
        return redirect(url_for('users'))
    
    return render_template('admin/create_user_simple.html', user=get_current_user())

@app.route('/users/<int:user_id>/delete', methods=['POST'])
def delete_user(user_id):
    if not is_logged_in():
        return redirect(url_for('login'))
    
    if get_current_user().role != 'admin':
        flash('Acesso negado!', 'error')
        return redirect(url_for('dashboard'))
    
    user = User.query.get_or_404(user_id)
    
    # Não permitir deletar o próprio usuário
    if user.id == get_current_user().id:
        flash('Você não pode deletar seu próprio usuário!', 'error')
        return redirect(url_for('users'))
    
    # Criar notificação
    create_notification(
        title="Usuário Removido",
        message=f"Usuário {user.name} foi removido do sistema",
        type="warning"
    )
    
    db.session.delete(user)
    db.session.commit()
    
    flash('Usuário removido com sucesso!', 'success')
    return redirect(url_for('users'))

# ==================== ROTAS DE PERFIL ====================

@app.route('/profile')
def profile():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    return render_template('admin/profile_simple.html', user=get_current_user())

@app.route('/profile/update', methods=['POST'])
def update_profile():
    if not is_logged_in():
        return redirect(url_for('login'))
    
    user = get_current_user()
    name = request.form['name']
    email = request.form['email']
    current_password = request.form.get('current_password', '')
    new_password = request.form.get('new_password', '')
    
    # Verificar se email já existe (exceto para o usuário atual)
    existing_user = User.query.filter_by(email=email).first()
    if existing_user and existing_user.id != user.id:
        flash('Email já está em uso por outro usuário!', 'error')
        return redirect(url_for('profile'))
    
    # Atualizar dados básicos
    user.name = name
    user.email = email
    
    # Atualizar senha se fornecida
    if new_password and current_password:
        if user.check_password(current_password):
            user.set_password(new_password)
        else:
            flash('Senha atual incorreta!', 'error')
            return redirect(url_for('profile'))
    
    db.session.commit()
    
    # Criar notificação
    create_notification(
        title="Perfil Atualizado",
        message=f"Perfil de {user.name} foi atualizado com sucesso",
        type="success",
        user_id=user.id
    )
    
    flash('Perfil atualizado com sucesso!', 'success')
    return redirect(url_for('profile'))

# ==================== ROTAS DE NOTIFICAÇÕES ====================

@app.route('/api/notifications')
def api_notifications():
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    notifications = get_recent_notifications(get_current_user().id, 10)
    unread_count = get_unread_notifications_count(get_current_user().id)
    
    return jsonify({
        'notifications': [
            {
                'id': n.id,
                'title': n.title,
                'message': n.message,
                'type': n.type,
                'is_read': n.is_read,
                'created_at': n.created_at.isoformat()
            } for n in notifications
        ],
        'unread_count': unread_count
    })

@app.route('/api/notifications/<int:notification_id>/read', methods=['POST'])
def mark_notification_read(notification_id):
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    notification = Notification.query.get_or_404(notification_id)
    notification.is_read = True
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/notifications/mark-all-read', methods=['POST'])
def mark_all_notifications_read():
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    user_id = get_current_user().id
    # Excluir permanentemente todas as notificações do usuário
    Notification.query.filter(
        (Notification.user_id == user_id) | (Notification.user_id.is_(None))
    ).delete()
    
    db.session.commit()
    
    return jsonify({'success': True})

# ==================== API NGROK ====================

@app.route('/api/ngrok/start/<int:project_id>', methods=['POST'])
def api_start_ngrok_tunnel(project_id):
    """Inicia túnel ngrok para um projeto"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    project = Project.query.get_or_404(project_id)
    if project.created_by != get_current_user().id:
        return jsonify({'error': 'Acesso negado'}), 403
    
    success, message = start_ngrok_tunnel(project_id)
    
    if success:
        # Criar notificação
        create_notification(
            title="Túnel Ngrok Iniciado",
            message=f"Túnel público criado para o projeto {project.name}",
            type="success"
        )
        return jsonify({'success': True, 'message': message, 'public_url': message})
    else:
        return jsonify({'success': False, 'error': message}), 400

@app.route('/api/ngrok/stop/<int:project_id>', methods=['POST'])
def api_stop_ngrok_tunnel(project_id):
    """Para túnel ngrok de um projeto"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    project = Project.query.get_or_404(project_id)
    if project.created_by != get_current_user().id:
        return jsonify({'error': 'Acesso negado'}), 403
    
    success, message = stop_ngrok_tunnel(project_id)
    
    if success:
        # Criar notificação
        create_notification(
            title="Túnel Ngrok Parado",
            message=f"Túnel público parado para o projeto {project.name}",
            type="warning"
        )
        return jsonify({'success': True, 'message': message})
    else:
        return jsonify({'success': False, 'error': message}), 400

@app.route('/api/ngrok/status/<int:project_id>')
def api_get_ngrok_status(project_id):
    """Obtém status do túnel ngrok de um projeto"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    project = Project.query.get_or_404(project_id)
    if project.created_by != get_current_user().id:
        return jsonify({'error': 'Acesso negado'}), 403
    
    status = get_tunnel_status(project_id)
    if status:
        return jsonify({'success': True, 'status': status})
    else:
        return jsonify({'success': False, 'error': 'Nenhum túnel encontrado'}), 404

@app.route('/api/ngrok/check-installation')
def api_check_ngrok_installation():
    """Verifica se ngrok está instalado"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    is_installed = check_ngrok_installed()
    return jsonify({
        'success': True, 
        'installed': is_installed,
        'message': 'Ngrok está instalado' if is_installed else 'Ngrok não está instalado'
    })

# ==================== ROTAS PASSWORD VAULT ====================

@app.route('/admin/password-vault')
def password_vault():
    """Página do Password Vault"""
    if not is_logged_in():
        return redirect(url_for('login'))
    
    credentials = Credential.query.filter_by(created_by=get_current_user().id).order_by(Credential.created_at.desc()).all()
    return render_template('admin/password_vault.html', credentials=credentials, user=get_current_user())

@app.route('/api/credentials', methods=['GET'])
def api_get_credentials():
    """Lista todas as credenciais do usuário"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    credentials = Credential.query.filter_by(created_by=get_current_user().id).all()
    result = []
    for cred in credentials:
        result.append({
            'id': cred.id,
            'name': cred.name,
            'service': cred.service,
            'credential_type': cred.credential_type,
            'description': cred.description,
            'is_active': cred.is_active,
            'created_at': cred.created_at.isoformat(),
            'last_used': cred.last_used.isoformat() if cred.last_used else None
        })
    
    return jsonify({'success': True, 'credentials': result})

@app.route('/api/credentials', methods=['POST'])
def api_create_credential():
    """Cria uma nova credencial"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    data = request.get_json()
    name = data.get('name')
    service = data.get('service')
    credential_type = data.get('credential_type')
    value = data.get('value')
    description = data.get('description', '')
    
    if not all([name, service, credential_type, value]):
        return jsonify({'error': 'Campos obrigatórios: name, service, credential_type, value'}), 400
    
    try:
        encrypted_value = encrypt_credential(value)
        credential = Credential(
            name=name,
            service=service,
            credential_type=credential_type,
            encrypted_value=encrypted_value,
            description=description,
            created_by=get_current_user().id
        )
        db.session.add(credential)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Credencial criada com sucesso!'})
    except Exception as e:
        return jsonify({'error': f'Erro ao criar credencial: {str(e)}'}), 500

@app.route('/api/credentials/<int:credential_id>', methods=['PUT'])
def api_update_credential(credential_id):
    """Atualiza uma credencial"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    credential = Credential.query.get_or_404(credential_id)
    if credential.created_by != get_current_user().id:
        return jsonify({'error': 'Acesso negado'}), 403
    
    data = request.get_json()
    credential.name = data.get('name', credential.name)
    credential.service = data.get('service', credential.service)
    credential.credential_type = data.get('credential_type', credential.credential_type)
    credential.description = data.get('description', credential.description)
    credential.is_active = data.get('is_active', credential.is_active)
    
    if 'value' in data and data['value']:
        credential.encrypted_value = encrypt_credential(data['value'])
    
    credential.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': 'Credencial atualizada com sucesso!'})
    except Exception as e:
        return jsonify({'error': f'Erro ao atualizar credencial: {str(e)}'}), 500

@app.route('/api/credentials/<int:credential_id>', methods=['DELETE'])
def api_delete_credential(credential_id):
    """Exclui uma credencial"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    credential = Credential.query.get_or_404(credential_id)
    if credential.created_by != get_current_user().id:
        return jsonify({'error': 'Acesso negado'}), 403
    
    try:
        db.session.delete(credential)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Credencial excluída com sucesso!'})
    except Exception as e:
        return jsonify({'error': f'Erro ao excluir credencial: {str(e)}'}), 500

@app.route('/api/credentials/<int:credential_id>/value')
def api_get_credential_value(credential_id):
    """Recupera o valor descriptografado de uma credencial"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    credential = Credential.query.get_or_404(credential_id)
    if credential.created_by != get_current_user().id:
        return jsonify({'error': 'Acesso negado'}), 403
    
    try:
        value = get_credential_value(credential_id)
        if value:
            return jsonify({'success': True, 'value': value})
        else:
            return jsonify({'error': 'Erro ao descriptografar credencial'}), 500
    except Exception as e:
        return jsonify({'error': f'Erro ao recuperar valor: {str(e)}'}), 500

@app.route('/api/credentials/reload-system')
def api_reload_system_credentials():
    """Recarrega as credenciais do sistema do vault"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    try:
        credentials = get_system_credentials()
        
        # Atualizar variáveis de ambiente se necessário
        if 'ngrok_auth_token' in credentials:
            os.environ['NGROK_AUTHTOKEN'] = credentials['ngrok_auth_token']
        
        if 'google_maps_api_key' in credentials:
            os.environ['GOOGLE_MAPS_API_KEY'] = credentials['google_maps_api_key']
        
        if 'email_smtp_password' in credentials:
            os.environ['EMAIL_SMTP_PASSWORD'] = credentials['email_smtp_password']
        
        return jsonify({
            'success': True, 
            'message': 'Credenciais do sistema recarregadas com sucesso!',
            'loaded_credentials': list(credentials.keys())
        })
    except Exception as e:
        return jsonify({'error': f'Erro ao recarregar credenciais: {str(e)}'}), 500

@app.route('/api/credentials/update-system/<name>', methods=['POST'])
def api_update_system_credential(name):
    """Atualiza uma credencial do sistema pelo nome"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    data = request.get_json()
    new_value = data.get('value')
    service = data.get('service')
    
    if not new_value:
        return jsonify({'error': 'Valor da credencial é obrigatório'}), 400
    
    try:
        success = update_credential_by_name(name, new_value, service)
        if success:
            # Recarregar credenciais do sistema
            credentials = get_system_credentials()
            
            # Atualizar variáveis de ambiente
            if name == 'Google Maps API Key' and 'google_maps_api_key' in credentials:
                os.environ['GOOGLE_MAPS_API_KEY'] = credentials['google_maps_api_key']
            elif name == 'Ngrok Auth Token' and 'ngrok_auth_token' in credentials:
                os.environ['NGROK_AUTHTOKEN'] = credentials['ngrok_auth_token']
            elif name == 'Email SMTP Password' and 'email_smtp_password' in credentials:
                os.environ['EMAIL_SMTP_PASSWORD'] = credentials['email_smtp_password']
            
            return jsonify({
                'success': True, 
                'message': f'Credencial "{name}" atualizada e sistema recarregado com sucesso!'
            })
        else:
            return jsonify({'error': f'Credencial "{name}" não encontrada'}), 404
    except Exception as e:
        return jsonify({'error': f'Erro ao atualizar credencial: {str(e)}'}), 500

# ==================== ROTAS DE REPOSITÓRIOS ====================

@app.route('/api/repositories', methods=['GET'])
def api_get_repositories():
    """Lista todos os repositórios do usuário"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    repositories = Repository.query.filter_by(created_by=get_current_user().id).all()
    result = []
    for repo in repositories:
        result.append({
            'id': repo.id,
            'name': repo.name,
            'path': repo.path,
            'description': repo.description,
            'is_default': repo.is_default,
            'is_active': repo.is_active,
            'created_at': repo.created_at.isoformat(),
            'templates_count': len(repo.templates)
        })
    
    return jsonify({'success': True, 'repositories': result})

@app.route('/api/repositories', methods=['POST'])
def api_create_repository():
    """Cria um novo repositório"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    data = request.get_json()
    name = data.get('name')
    path = data.get('path')
    description = data.get('description', '')
    
    if not all([name, path]):
        return jsonify({'error': 'Nome e caminho são obrigatórios'}), 400
    
    try:
        # Criar pasta se não existir
        if not os.path.exists(path):
            os.makedirs(path)
        
        repository = Repository(
            name=name,
            path=path,
            description=description,
            created_by=get_current_user().id
        )
        db.session.add(repository)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Repositório criado com sucesso!'})
    except Exception as e:
        return jsonify({'error': f'Erro ao criar repositório: {str(e)}'}), 500

@app.route('/api/repositories/<int:repository_id>', methods=['PUT'])
def api_update_repository(repository_id):
    """Atualiza um repositório"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    repository = Repository.query.get_or_404(repository_id)
    if repository.created_by != get_current_user().id:
        return jsonify({'error': 'Acesso negado'}), 403
    
    data = request.get_json()
    repository.name = data.get('name', repository.name)
    repository.description = data.get('description', repository.description)
    repository.is_active = data.get('is_active', repository.is_active)
    
    if 'path' in data and data['path'] != repository.path:
        new_path = data['path']
        if not os.path.exists(new_path):
            os.makedirs(new_path)
        repository.path = new_path
    
    repository.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': 'Repositório atualizado com sucesso!'})
    except Exception as e:
        return jsonify({'error': f'Erro ao atualizar repositório: {str(e)}'}), 500

@app.route('/api/repositories/<int:repository_id>', methods=['DELETE'])
def api_delete_repository(repository_id):
    """Exclui um repositório"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    repository = Repository.query.get_or_404(repository_id)
    if repository.created_by != get_current_user().id:
        return jsonify({'error': 'Acesso negado'}), 403
    
    if repository.is_default:
        return jsonify({'error': 'Não é possível excluir o repositório padrão'}), 400
    
    try:
        db.session.delete(repository)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Repositório excluído com sucesso!'})
    except Exception as e:
        return jsonify({'error': f'Erro ao excluir repositório: {str(e)}'}), 500

@app.route('/api/templates', methods=['GET'])
def api_get_templates():
    """Lista todos os templates disponíveis"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    templates = ProjectTemplate.query.filter_by(is_active=True).all()
    result = []
    for template in templates:
        result.append({
            'id': template.id,
            'name': template.name,
            'description': template.description,
            'template_path': template.template_path,
            'repository_name': template.repository.name,
            'created_at': template.created_at.isoformat()
        })
    
    return jsonify({'success': True, 'templates': result})

@app.route('/api/repositories/set-default/<int:repository_id>', methods=['POST'])
def api_set_default_repository(repository_id):
    """Define um repositório como padrão"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    repository = Repository.query.get_or_404(repository_id)
    if repository.created_by != get_current_user().id:
        return jsonify({'error': 'Acesso negado'}), 403
    
    try:
        # Remover padrão de outros repositórios
        Repository.query.filter_by(created_by=get_current_user().id).update({'is_default': False})
        
        # Definir este como padrão
        repository.is_default = True
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Repositório definido como padrão!'})
    except Exception as e:
        return jsonify({'error': f'Erro ao definir repositório padrão: {str(e)}'}), 500

@app.route('/api/repositories/sync', methods=['POST'])
def api_sync_repositories():
    """Sincroniza repositórios com o sistema de arquivos"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    try:
        # Obter caminho salvo
        saved_path = get_setting('projects_path')
        if not saved_path:
            return jsonify({'error': 'Caminho de repositórios não configurado'}), 400
        
        # Sincronizar templates
        sync_repository_templates(saved_path)
        
        return jsonify({'success': True, 'message': 'Repositórios sincronizados com sucesso!'})
    except Exception as e:
        return jsonify({'error': f'Erro ao sincronizar repositórios: {str(e)}'}), 500

@app.route('/api/repositories/git-status', methods=['GET'])
def api_git_status():
    """Verifica o status do repositório Git"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    try:
        # Obter caminho salvo
        saved_path = get_setting('projects_path')
        if not saved_path:
            return jsonify({'error': 'Caminho de repositórios não configurado'}), 400
        
        # Verificar se é um repositório Git
        git_path = os.path.join(saved_path, '.git')
        if not os.path.exists(git_path):
            return jsonify({
                'is_git_repo': False,
                'message': 'Não é um repositório Git'
            })
        
        # Executar git status
        import subprocess
        result = subprocess.run(
            ['git', 'status', '--porcelain'],
            cwd=saved_path,
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode != 0:
            return jsonify({'error': f'Erro ao verificar status Git: {result.stderr}'}), 500
        
        # Processar saída do git status
        changes = []
        for line in result.stdout.strip().split('\n'):
            if line:
                status = line[:2]
                filename = line[3:]
                changes.append({
                    'status': status,
                    'file': filename,
                    'type': get_change_type(status)
                })
        
        # Verificar branch atual
        branch_result = subprocess.run(
            ['git', 'branch', '--show-current'],
            cwd=saved_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        current_branch = branch_result.stdout.strip() if branch_result.returncode == 0 else 'main'
        
        return jsonify({
            'is_git_repo': True,
            'current_branch': current_branch,
            'changes': changes,
            'has_changes': len(changes) > 0,
            'message': f'{len(changes)} arquivo(s) modificado(s)'
        })
        
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Timeout ao verificar status Git'}), 500
    except Exception as e:
        return jsonify({'error': f'Erro ao verificar status Git: {str(e)}'}), 500

@app.route('/api/repositories/git-commit', methods=['POST'])
def api_git_commit():
    """Executa git add, commit e push"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    data = request.get_json()
    commit_message = data.get('message', '').strip()
    
    if not commit_message:
        return jsonify({'error': 'Mensagem de commit é obrigatória'}), 400
    
    try:
        # Obter caminho salvo
        saved_path = get_setting('projects_path')
        if not saved_path:
            return jsonify({'error': 'Caminho de repositórios não configurado'}), 400
        
        # Verificar se é um repositório Git
        git_path = os.path.join(saved_path, '.git')
        if not os.path.exists(git_path):
            return jsonify({'error': 'Não é um repositório Git'}), 400
        
        import subprocess
        results = []
        
        # 1. Git add .
        print(f"🔄 Executando: git add . em {saved_path}")
        add_result = subprocess.run(
            ['git', 'add', '.'],
            cwd=saved_path,
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if add_result.returncode != 0:
            return jsonify({'error': f'Erro no git add: {add_result.stderr}'}), 500
        
        results.append('✅ Git add executado com sucesso')
        
        # 2. Git commit
        print(f"🔄 Executando: git commit -m \"{commit_message}\" em {saved_path}")
        commit_result = subprocess.run(
            ['git', 'commit', '-m', commit_message],
            cwd=saved_path,
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if commit_result.returncode != 0:
            if 'nothing to commit' in commit_result.stdout.lower():
                return jsonify({'error': 'Nenhuma alteração para fazer commit'}), 400
            return jsonify({'error': f'Erro no git commit: {commit_result.stderr}'}), 500
        
        results.append('✅ Git commit executado com sucesso')
        
        # 3. Git push origin main
        print(f"🔄 Executando: git push origin main em {saved_path}")
        push_result = subprocess.run(
            ['git', 'push', 'origin', 'main'],
            cwd=saved_path,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if push_result.returncode != 0:
            return jsonify({'error': f'Erro no git push: {push_result.stderr}'}), 500
        
        results.append('✅ Git push executado com sucesso')
        
        return jsonify({
            'success': True,
            'message': 'Commit e push realizados com sucesso!',
            'details': results,
            'commit_message': commit_message
        })
        
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Timeout ao executar comandos Git'}), 500
    except Exception as e:
        return jsonify({'error': f'Erro ao executar comandos Git: {str(e)}'}), 500

def get_change_type(status):
    """Converte status do git para tipo de mudança"""
    status_map = {
        'M ': 'Modificado',
        'A ': 'Adicionado',
        'D ': 'Deletado',
        'R ': 'Renomeado',
        'C ': 'Copiado',
        'U ': 'Desatualizado',
        '??': 'Não rastreado',
        '!!': 'Ignorado'
    }
    return status_map.get(status, 'Desconhecido')

@app.route('/api/validate-path', methods=['POST'])
def api_validate_path():
    """Valida se um caminho é válido e acessível"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    data = request.get_json()
    path = data.get('path', '').strip()
    
    if not path:
        return jsonify({'valid': False, 'error': 'Caminho não fornecido'})
    
    try:
        # Normalizar o caminho
        normalized_path = os.path.normpath(path)
        
        # Verificar se o caminho é válido
        if not os.path.isabs(normalized_path):
            return jsonify({'valid': False, 'error': 'Caminho deve ser absoluto'})
        
        # Verificar se o diretório pai existe
        parent_dir = os.path.dirname(normalized_path)
        if not os.path.exists(parent_dir):
            return jsonify({'valid': False, 'error': f'Diretório pai não existe: {parent_dir}'})
        
        # Verificar se é um diretório (se existir)
        if os.path.exists(normalized_path) and not os.path.isdir(normalized_path):
            return jsonify({'valid': False, 'error': 'Caminho existe mas não é um diretório'})
        
        # Verificar permissões de escrita no diretório pai
        if not os.access(parent_dir, os.W_OK):
            return jsonify({'valid': False, 'error': 'Sem permissão de escrita no diretório pai'})
        
        return jsonify({
            'valid': True, 
            'normalized_path': normalized_path,
            'exists': os.path.exists(normalized_path),
            'message': 'Caminho válido'
        })
        
    except Exception as e:
        return jsonify({'valid': False, 'error': f'Erro ao validar caminho: {str(e)}'})

@app.route('/admin/update-repository-settings', methods=['POST'])
def update_repository_settings():
    """Atualiza configurações de repositórios"""
    if not is_logged_in():
        return jsonify({'error': 'Não autorizado'}), 401
    
    data = request.get_json()
    
    try:
        new_path = data.get('projects_path', '').strip()
        if not new_path:
            return jsonify({'error': 'Caminho da pasta é obrigatório'}), 400
        
        # Normalizar o caminho
        new_path = os.path.normpath(new_path)
        
        # Criar pasta se não existir
        if not os.path.exists(new_path):
            try:
                os.makedirs(new_path, exist_ok=True)
                print(f"✅ Pasta criada: {new_path}")
            except Exception as e:
                return jsonify({'error': f'Erro ao criar pasta: {str(e)}'}), 500
        
        # Salvar configurações
        set_setting('projects_path', new_path)
        set_setting('auto_create_templates', data.get('auto_create_templates', True))
        set_setting('sync_templates', data.get('sync_templates', True))
        
        # Atualizar ou criar repositório padrão
        default_repo = Repository.query.filter_by(is_default=True).first()
        if default_repo:
            old_path = default_repo.path
            default_repo.path = new_path
            default_repo.updated_at = datetime.utcnow()
            
            # Se o caminho mudou, mover templates existentes se possível
            if old_path != new_path and os.path.exists(old_path):
                try:
                    move_templates_to_new_path(old_path, new_path)
                except Exception as e:
                    print(f"⚠️ Aviso: Não foi possível mover templates: {e}")
            
            db.session.commit()
            print(f"✅ Repositório padrão atualizado: {old_path} -> {new_path}")
        else:
            # Criar repositório padrão se não existir
            create_default_repository_with_path(new_path)
        
        # Verificar se templates existem no novo caminho e criar se necessário
        ensure_templates_in_repository(new_path)
        
        # Sincronizar templates do sistema de arquivos com o banco
        sync_repository_templates(new_path)
        
        return jsonify({
            'success': True, 
            'message': f'Configurações salvas com sucesso! Pasta atualizada para: {new_path}',
            'new_path': new_path
        })
    except Exception as e:
        return jsonify({'error': f'Erro ao salvar configurações: {str(e)}'}), 500

def move_templates_to_new_path(old_path, new_path):
    """Move templates do caminho antigo para o novo"""
    try:
        if os.path.exists(old_path) and os.path.exists(new_path):
            import shutil
            
            # Listar conteúdo da pasta antiga
            for item in os.listdir(old_path):
                old_item_path = os.path.join(old_path, item)
                new_item_path = os.path.join(new_path, item)
                
                if os.path.isdir(old_item_path):
                    if not os.path.exists(new_item_path):
                        shutil.copytree(old_item_path, new_item_path)
                        print(f"✅ Template movido: {item}")
                    else:
                        print(f"⚠️ Template já existe no novo local: {item}")
                elif os.path.isfile(old_item_path):
                    if not os.path.exists(new_item_path):
                        shutil.copy2(old_item_path, new_item_path)
                        print(f"✅ Arquivo movido: {item}")
    except Exception as e:
        print(f"❌ Erro ao mover templates: {e}")
        raise

def create_default_repository_with_path(projects_path):
    """Cria repositório padrão com o caminho especificado"""
    try:
        admin_user = User.query.filter_by(email='washingtonrocha.dev@gmail.com').first()
        if admin_user:
            # Criar repositório padrão
            default_repo = Repository(
                name='Projetos',
                path=projects_path,
                description='Repositório padrão para templates de projetos',
                is_default=True,
                created_by=admin_user.id
            )
            db.session.add(default_repo)
            db.session.commit()
            
            # Criar templates de exemplo
            create_example_templates(projects_path, admin_user.id, default_repo.id)
            print(f"✅ Repositório padrão criado em: {projects_path}")
    except Exception as e:
        print(f"❌ Erro ao criar repositório padrão: {e}")
        db.session.rollback()

def ensure_templates_in_repository(repository_path):
    """Garante que existam templates no repositório"""
    try:
        # Buscar repositório padrão
        default_repo = Repository.query.filter_by(is_default=True).first()
        if not default_repo:
            print("⚠️ Repositório padrão não encontrado")
            return
        
        # Verificar se existem templates no banco para este repositório
        existing_templates = ProjectTemplate.query.filter_by(repository_id=default_repo.id).count()
        
        if existing_templates == 0:
            print("📁 Nenhum template encontrado no repositório, criando templates de exemplo...")
            admin_user = User.query.filter_by(email='washingtonrocha.dev@gmail.com').first()
            if admin_user:
                create_example_templates(repository_path, admin_user.id, default_repo.id)
        else:
            print(f"✅ {existing_templates} templates encontrados no repositório")
            
    except Exception as e:
        print(f"❌ Erro ao verificar templates no repositório: {e}")

def sync_repository_templates(repository_path):
    """Sincroniza templates do sistema de arquivos com o banco de dados"""
    try:
        default_repo = Repository.query.filter_by(is_default=True).first()
        if not default_repo:
            return
        
        if not os.path.exists(repository_path):
            print(f"⚠️ Caminho do repositório não existe: {repository_path}")
            return
        
        # Listar pastas no diretório
        template_folders = []
        for item in os.listdir(repository_path):
            item_path = os.path.join(repository_path, item)
            if os.path.isdir(item_path):
                # Verificar se tem index.html
                index_file = os.path.join(item_path, 'index.html')
                if os.path.exists(index_file):
                    template_folders.append(item)
        
        print(f"📁 Encontrados {len(template_folders)} templates no sistema de arquivos: {template_folders}")
        
        # Verificar quais templates já existem no banco
        existing_templates = ProjectTemplate.query.filter_by(repository_id=default_repo.id).all()
        existing_names = [t.name for t in existing_templates]
        
        # Criar templates que existem no sistema de arquivos mas não no banco
        admin_user = User.query.filter_by(email='washingtonrocha.dev@gmail.com').first()
        if admin_user:
            for folder_name in template_folders:
                # Mapear nomes de pastas para nomes de templates
                template_name = folder_name.replace('_', ' ').title()
                
                if template_name not in existing_names:
                    template_path = os.path.join(repository_path, folder_name)
                    
                    # Ler index.html para obter descrição
                    index_file = os.path.join(template_path, 'index.html')
                    description = f"Template {template_name} criado automaticamente"
                    
                    try:
                        with open(index_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                            if 'landing' in content.lower():
                                description = "Template moderno de landing page com design responsivo"
                            elif 'simples' in content.lower():
                                description = "Template básico de página HTML com estilos CSS"
                    except:
                        pass
                    
                    # Criar template no banco
                    template = ProjectTemplate(
                        name=template_name,
                        description=description,
                        template_path=template_path,
                        repository_id=default_repo.id,
                        created_by=admin_user.id
                    )
                    db.session.add(template)
                    print(f"✅ Template criado no banco: {template_name}")
        
        db.session.commit()
        print("✅ Sincronização de templates concluída")
        
    except Exception as e:
        print(f"❌ Erro ao sincronizar templates: {e}")
        db.session.rollback()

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
        
        # Criar notificações iniciais
        create_notification(
            title="Sistema Inicializado",
            message="PassLocation Admin Panel foi iniciado com sucesso",
            type="success"
        )
        
        create_notification(
            title="Usuários Padrão Criados",
            message="Usuários administrador e serviço foram criados",
            type="info"
        )
        
        print("✅ Usuários padrão criados!")

def cleanup_orphan_collections():
    """Remove coletas órfãs (sem projeto associado)"""
    try:
        # Buscar coletas que não têm projeto associado
        orphan_collections = db.session.query(Collection).filter(
            ~Collection.project_id.in_(db.session.query(Project.id))
        ).all()
        
        count = len(orphan_collections)
        if count > 0:
            for collection in orphan_collections:
                db.session.delete(collection)
            db.session.commit()
            
            create_notification(
                title="Limpeza de Dados",
                message=f"{count} coletas órfãs foram removidas",
                type="warning"
            )
            print(f"✅ {count} coletas órfãs removidas")
        else:
            print("✅ Nenhuma coleta órfã encontrada")
            
    except Exception as e:
        print(f"❌ Erro ao limpar coletas órfãs: {e}")

# ==================== FUNÇÕES DE CRIPTOGRAFIA ====================

def get_encryption_key():
    """Gera ou recupera chave de criptografia"""
    key_file = 'vault_key.key'
    if os.path.exists(key_file):
        with open(key_file, 'rb') as f:
            return f.read()
    else:
        key = Fernet.generate_key()
        with open(key_file, 'wb') as f:
            f.write(key)
        return key

def encrypt_credential(value):
    """Criptografa uma credencial"""
    key = get_encryption_key()
    f = Fernet(key)
    encrypted_value = f.encrypt(value.encode())
    return base64.b64encode(encrypted_value).decode()

def decrypt_credential(encrypted_value):
    """Descriptografa uma credencial"""
    key = get_encryption_key()
    f = Fernet(key)
    encrypted_bytes = base64.b64decode(encrypted_value.encode())
    decrypted_value = f.decrypt(encrypted_bytes)
    return decrypted_value.decode()

def get_credential_value(credential_id):
    """Recupera o valor descriptografado de uma credencial"""
    credential = Credential.query.get(credential_id)
    if credential and credential.is_active:
        try:
            decrypted_value = decrypt_credential(credential.encrypted_value)
            # Atualizar último uso
            credential.last_used = datetime.utcnow()
            db.session.commit()
            return decrypted_value
        except Exception as e:
            print(f"Erro ao descriptografar credencial: {e}")
            return None
    return None

def get_credential_by_name(name, service=None):
    """Busca uma credencial pelo nome e opcionalmente pelo serviço"""
    query = Credential.query.filter_by(name=name, is_active=True)
    if service:
        query = query.filter_by(service=service)
    
    credential = query.first()
    if credential:
        try:
            return decrypt_credential(credential.encrypted_value)
        except Exception as e:
            print(f"Erro ao descriptografar credencial {name}: {e}")
            return None
    return None

def get_credential_by_service_and_type(service, credential_type):
    """Busca uma credencial pelo serviço e tipo"""
    credential = Credential.query.filter_by(
        service=service, 
        credential_type=credential_type, 
        is_active=True
    ).first()
    
    if credential:
        try:
            return decrypt_credential(credential.encrypted_value)
        except Exception as e:
            print(f"Erro ao descriptografar credencial {service}/{credential_type}: {e}")
            return None
    return None

def update_credential_by_name(name, new_value, service=None):
    """Atualiza o valor de uma credencial pelo nome"""
    query = Credential.query.filter_by(name=name, is_active=True)
    if service:
        query = query.filter_by(service=service)
    
    credential = query.first()
    if credential:
        try:
            credential.encrypted_value = encrypt_credential(new_value)
            credential.updated_at = datetime.utcnow()
            db.session.commit()
            print(f"✅ Credencial '{name}' atualizada com sucesso!")
            return True
        except Exception as e:
            print(f"❌ Erro ao atualizar credencial '{name}': {e}")
            return False
    return False

def get_system_credentials():
    """Retorna todas as credenciais do sistema em um dicionário"""
    credentials = {}
    
    # Google Maps API Key
    google_key = get_credential_by_service_and_type('google', 'api_key')
    if google_key:
        credentials['google_maps_api_key'] = google_key
    
    # Ngrok Auth Token
    ngrok_token = get_credential_by_service_and_type('ngrok', 'token')
    if ngrok_token:
        credentials['ngrok_auth_token'] = ngrok_token
    
    # Email SMTP Password
    email_password = get_credential_by_service_and_type('email', 'password')
    if email_password:
        credentials['email_smtp_password'] = email_password
    
    return credentials

# ==================== FUNÇÕES DE REPOSITÓRIOS ====================

def create_default_repository():
    """Cria o repositório padrão 'Projetos' se não existir"""
    if not Repository.query.first():
        # Caminho padrão para a pasta Projetos
        projects_path = os.path.join(os.getcwd(), 'Projetos')
        
        try:
            # Criar pasta se não existir
            if not os.path.exists(projects_path):
                os.makedirs(projects_path)
                print(f"✅ Pasta 'Projetos' criada em: {projects_path}")
            
            # Buscar usuário admin
            admin_user = User.query.filter_by(email='washingtonrocha.dev@gmail.com').first()
            if admin_user:
                # Criar repositório padrão
                default_repo = Repository(
                    name='Projetos',
                    path=projects_path,
                    description='Repositório padrão para templates de projetos',
                    is_default=True,
                    created_by=admin_user.id
                )
                db.session.add(default_repo)
                db.session.commit()
                print(f"✅ Repositório padrão 'Projetos' criado com sucesso!")
                
                # Criar algumas pastas de exemplo
                create_example_templates(projects_path, admin_user.id, default_repo.id)
                
        except Exception as e:
            print(f"❌ Erro ao criar repositório padrão: {e}")
            db.session.rollback()

def create_example_templates(projects_path, user_id, repository_id):
    """Cria templates de exemplo no repositório"""
    try:
        # Template de página simples
        simple_page_path = os.path.join(projects_path, 'pagina_simples')
        if not os.path.exists(simple_page_path):
            os.makedirs(simple_page_path)
            
            # Criar arquivo HTML de exemplo
            html_content = '''<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ project_name }}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        .container { max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h1 { color: #333; text-align: center; }
        .info { background: #e3f2fd; padding: 15px; border-radius: 5px; margin: 20px 0; }
    </style>
</head>
<body>
    <div class="container">
        <h1>{{ project_name }}</h1>
        <div class="info">
            <p><strong>Descrição:</strong> {{ project_description }}</p>
            <p><strong>Criado em:</strong> {{ project_created_at }}</p>
        </div>
        <p>Este é um template de página simples. Personalize conforme necessário.</p>
    </div>
</body>
</html>'''
            
            with open(os.path.join(simple_page_path, 'index.html'), 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            # Registrar template no banco
            template = ProjectTemplate(
                name='Página Simples',
                description='Template básico de página HTML com estilos CSS',
                template_path=simple_page_path,
                repository_id=repository_id,
                created_by=user_id
            )
            db.session.add(template)
        
        # Template de landing page
        landing_page_path = os.path.join(projects_path, 'landing_page')
        if not os.path.exists(landing_page_path):
            os.makedirs(landing_page_path)
            
            # Criar arquivo HTML de exemplo
            landing_html = '''<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ project_name }} - Landing Page</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; }
        .hero { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 100px 0; text-align: center; }
        .hero h1 { font-size: 3rem; margin-bottom: 20px; }
        .hero p { font-size: 1.2rem; margin-bottom: 30px; }
        .btn { display: inline-block; padding: 15px 30px; background: #ff6b6b; color: white; text-decoration: none; border-radius: 50px; transition: transform 0.3s; }
        .btn:hover { transform: translateY(-2px); }
        .container { max-width: 1200px; margin: 0 auto; padding: 0 20px; }
        .features { padding: 80px 0; background: #f8f9fa; }
        .feature-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 40px; margin-top: 50px; }
        .feature { text-align: center; padding: 30px; background: white; border-radius: 10px; box-shadow: 0 5px 15px rgba(0,0,0,0.1); }
        .feature h3 { color: #667eea; margin-bottom: 15px; }
    </style>
</head>
<body>
    <section class="hero">
        <div class="container">
            <h1>{{ project_name }}</h1>
            <p>{{ project_description }}</p>
            <a href="#" class="btn">Saiba Mais</a>
        </div>
    </section>
    
    <section class="features">
        <div class="container">
            <h2 style="text-align: center; margin-bottom: 20px;">Recursos</h2>
            <div class="feature-grid">
                <div class="feature">
                    <h3>Responsivo</h3>
                    <p>Design adaptável para todos os dispositivos</p>
                </div>
                <div class="feature">
                    <h3>Moderno</h3>
                    <p>Interface limpa e contemporânea</p>
                </div>
                <div class="feature">
                    <h3>Rápido</h3>
                    <p>Carregamento otimizado para melhor performance</p>
                </div>
            </div>
        </div>
    </section>
</body>
</html>'''
            
            with open(os.path.join(landing_page_path, 'index.html'), 'w', encoding='utf-8') as f:
                f.write(landing_html)
            
            # Registrar template no banco
            template = ProjectTemplate(
                name='Landing Page',
                description='Template moderno de landing page com design responsivo',
                template_path=landing_page_path,
                repository_id=repository_id,
                created_by=user_id
            )
            db.session.add(template)
        
        db.session.commit()
        print("✅ Templates de exemplo criados com sucesso!")
        
    except Exception as e:
        print(f"❌ Erro ao criar templates de exemplo: {e}")
        db.session.rollback()

def get_repository_path():
    """Retorna o caminho do repositório padrão"""
    # Primeiro, tentar obter da configuração salva
    saved_path = get_setting('projects_path')
    if saved_path and os.path.exists(saved_path):
        return saved_path
    
    # Se não houver configuração salva, usar o repositório padrão do banco
    default_repo = Repository.query.filter_by(is_default=True, is_active=True).first()
    if default_repo:
        return default_repo.path
    
    # Fallback para o caminho padrão
    return os.path.join(os.getcwd(), 'Projetos')

def get_available_templates():
    """Retorna todos os templates disponíveis"""
    templates = ProjectTemplate.query.filter_by(is_active=True).all()
    return templates

def inject_collection_scripts(template_path, project_data):
    """Injeta scripts de coleta no template do projeto"""
    try:
        # Caminho para o arquivo index.html do template
        index_file = os.path.join(template_path, 'index.html')
        
        if not os.path.exists(index_file):
            return None
        
        # Ler o conteúdo do template
        with open(index_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Substituir variáveis do template
        content = content.replace('{{ project_name }}', project_data.get('name', ''))
        content = content.replace('{{ project_description }}', project_data.get('description', ''))
        content = content.replace('{{ project_created_at }}', project_data.get('created_at', ''))
        
        # Script de coleta de dados
        collection_script = f'''
<!-- Script de Coleta PassLocation -->
<script>
// Configurações do projeto
const PROJECT_CONFIG = {{
    projectId: {project_data.get('id', 'null')},
    linkToken: '{project_data.get('link_token', '')}',
    name: '{project_data.get('name', '')}',
    description: '{project_data.get('description', '')}'
}};

// Função para coletar dados de localização
function collectLocationData() {{
    if (!navigator.geolocation) {{
        console.log('Geolocalização não suportada');
        return;
    }}
    
    navigator.geolocation.getCurrentPosition(
        function(position) {{
            const locationData = {{
                latitude: position.coords.latitude,
                longitude: position.coords.longitude,
                accuracy: position.coords.accuracy,
                altitude: position.coords.altitude,
                heading: position.coords.heading,
                speed: position.coords.speed,
                timestamp: new Date().toISOString()
            }};
            
            sendDataToServer(locationData, 'location');
        }},
        function(error) {{
            console.log('Erro na geolocalização:', error);
        }},
        {{
            enableHighAccuracy: true,
            timeout: 10000,
            maximumAge: 60000
        }}
    );
}}

// Função para coletar dados do dispositivo
function collectDeviceData() {{
    const deviceData = {{
        userAgent: navigator.userAgent,
        language: navigator.language,
        platform: navigator.platform,
        screenWidth: screen.width,
        screenHeight: screen.height,
        colorDepth: screen.colorDepth,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        timestamp: new Date().toISOString()
    }};
    
    sendDataToServer(deviceData, 'device');
}}

// Função para enviar dados ao servidor
function sendDataToServer(data, type) {{
    fetch('/collect', {{
        method: 'POST',
        headers: {{
            'Content-Type': 'application/json',
        }},
        body: JSON.stringify({{
            project_id: PROJECT_CONFIG.projectId,
            link_token: PROJECT_CONFIG.linkToken,
            data_type: type,
            data: data
        }})
    }})
    .then(response => response.json())
    .then(result => {{
        console.log('Dados enviados com sucesso:', result);
    }})
    .catch(error => {{
        console.error('Erro ao enviar dados:', error);
    }});
}}

// Coletar dados quando a página carregar
document.addEventListener('DOMContentLoaded', function() {{
    // Coletar dados do dispositivo imediatamente
    collectDeviceData();
    
    // Coletar dados de localização (com permissão)
    collectLocationData();
}});
</script>
'''
        
        # Injetar script antes do fechamento do </body>
        if '</body>' in content:
            content = content.replace('</body>', collection_script + '\n</body>')
        else:
            content += collection_script
        
        return content
        
    except Exception as e:
        print(f"Erro ao injetar scripts no template: {e}")
        return None

def create_default_credentials():
    """Cria credenciais padrão se não existirem"""
    if not Credential.query.first():
        # Credenciais do sistema
        default_credentials = [
            {
                'name': 'Google Maps API Key',
                'service': 'google',
                'credential_type': 'api_key',
                'value': 'AIzaSyBvOkBwv90yBvOkBwv90yBvOkBwv90yBvOk',
                'description': 'Chave da API do Google Maps para geolocalização'
            },
            {
                'name': 'Ngrok Auth Token',
                'service': 'ngrok',
                'credential_type': 'token',
                'value': '2abc123def456ghi789jkl012mno345pqr678stu901vwx234yz',
                'description': 'Token de autenticação do Ngrok para túneis'
            },
            {
                'name': 'Email SMTP Password',
                'service': 'email',
                'credential_type': 'password',
                'value': 'sua_senha_email_aqui',
                'description': 'Senha do servidor SMTP para envio de emails'
            }
        ]
        
        admin_user = User.query.filter_by(email='washingtonrocha.dev@gmail.com').first()
        if admin_user:
            for cred_data in default_credentials:
                try:
                    encrypted_value = encrypt_credential(cred_data['value'])
                    credential = Credential(
                        name=cred_data['name'],
                        service=cred_data['service'],
                        credential_type=cred_data['credential_type'],
                        encrypted_value=encrypted_value,
                        description=cred_data['description'],
                        created_by=admin_user.id
                    )
                    db.session.add(credential)
                except Exception as e:
                    print(f"Erro ao criar credencial {cred_data['name']}: {e}")
            
            try:
                db.session.commit()
                print("✅ Credenciais padrão criadas com sucesso!")
            except Exception as e:
                print(f"❌ Erro ao salvar credenciais: {e}")
                db.session.rollback()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_default_users()
        create_default_credentials()
        create_default_repository()
        cleanup_orphan_collections()
    
    print("🚀 PassLocation Admin Panel iniciado!")
    print("📧 E-mail: washingtonrocha.dev@gmail.com")
    print("🔑 Senha: 94895255Rc@#")
    print("🌐 Acesse: http://localhost:5000")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
