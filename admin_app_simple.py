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
from datetime import datetime, timedelta
import sqlite3
import threading
import time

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
    files = db.Column(db.Text)  # JSON com informações dos arquivos
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    creator = db.relationship('User', backref='projects')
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

# ==================== FUNÇÕES AUXILIARES ====================

def generate_link_token():
    """Gera token único para links"""
    return hashlib.md5(str(uuid.uuid4()).encode()).hexdigest()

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
        
        # Gerar token único
        link_token = generate_link_token()
        
        # Criar projeto
        project = Project(
            name=name,
            description=description,
            link_token=link_token,
            custom_domain=custom_domain,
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
    
    # Criar notificação
    create_notification(
        title="Projeto Removido",
        message=f"Projeto {project.name} foi removido com sucesso",
        type="warning"
    )
    
    # Remover coletas vinculadas (por segurança adicional além do cascade)
    Collection.query.filter_by(project_id=project.id).delete(synchronize_session=False)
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
    """Link público que injeta o script de coleta"""
    project = Project.query.filter_by(link_token=token, is_active=True).first()
    
    if not project:
        return "Link não encontrado ou inativo", 404
    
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
    
    return render_template('admin/settings_simple.html', user=get_current_user())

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

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_default_users()
        cleanup_orphan_collections()
    
    print("🚀 PassLocation Admin Panel iniciado!")
    print("📧 E-mail: washingtonrocha.dev@gmail.com")
    print("🔑 Senha: 94895255Rc@#")
    print("🌐 Acesse: http://localhost:5000")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
