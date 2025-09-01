from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from flask_bcrypt import Bcrypt
from app import db
from models import User, Patient, Professional, AuditLog
from datetime import datetime
import uuid

auth_bp = Blueprint('auth', __name__)
bcrypt = Bcrypt()

@auth_bp.route('/register', methods=['POST'])
def register():
    """Registrar novo usuário"""
    try:
        data = request.get_json()
        
        # Validar dados obrigatórios
        required_fields = ['username', 'email', 'password', 'role']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Campo obrigatório: {field}'}), 400
        
        # Verificar se usuário já existe
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Nome de usuário já existe'}), 400
        
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email já existe'}), 400
        
        # Criar hash da senha
        password_hash = bcrypt.generate_password_hash(data['password']).decode('utf-8')
        
        # Criar usuário
        user = User(
            id=str(uuid.uuid4()),
            username=data['username'],
            email=data['email'],
            password_hash=password_hash,
            role=data['role']
        )
        
        db.session.add(user)
        db.session.commit()
        
        # Log de auditoria
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            user_id=user.id,
            action='user_registration',
            table_name='users',
            record_id=user.id,
            new_values=str(data),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Usuário registrado com sucesso',
            'user_id': user.id,
            'username': user.username,
            'role': user.role
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """Login de usuário"""
    try:
        data = request.get_json()
        
        if not data or 'username' not in data or 'password' not in data:
            return jsonify({'error': 'Username e password são obrigatórios'}), 400
        
        # Buscar usuário
        user = User.query.filter_by(username=data['username']).first()
        
        if not user or not bcrypt.check_password_hash(user.password_hash, data['password']):
            return jsonify({'error': 'Credenciais inválidas'}), 401
        
        if not user.is_active:
            return jsonify({'error': 'Usuário inativo'}), 401
        
        # Gerar token JWT
        access_token = create_access_token(identity=user.id)
        
        # Log de auditoria
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            user_id=user.id,
            action='user_login',
            table_name='users',
            record_id=user.id,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Login realizado com sucesso',
            'access_token': access_token,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Obter perfil do usuário logado"""
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        profile_data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role,
            'is_active': user.is_active,
            'created_at': user.created_at.isoformat()
        }
        
        # Adicionar dados específicos baseado no papel
        if user.role == 'patient' and user.patient:
            profile_data['patient_info'] = {
                'full_name': user.patient.full_name,
                'cpf': user.patient.cpf,
                'phone': user.patient.phone
            }
        elif user.role in ['doctor', 'nurse'] and user.professional:
            profile_data['professional_info'] = {
                'full_name': user.professional.full_name,
                'crm_coren': user.professional.crm_coren,
                'specialty': user.professional.specialty
            }
        
        return jsonify(profile_data), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/change-password', methods=['PUT'])
@jwt_required()
def change_password():
    """Alterar senha do usuário"""
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data or 'current_password' not in data or 'new_password' not in data:
            return jsonify({'error': 'Senha atual e nova senha são obrigatórias'}), 400
        
        user = User.query.get(current_user_id)
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        # Verificar senha atual
        if not bcrypt.check_password_hash(user.password_hash, data['current_password']):
            return jsonify({'error': 'Senha atual incorreta'}), 401
        
        # Gerar nova hash
        new_password_hash = bcrypt.generate_password_hash(data['new_password']).decode('utf-8')
        user.password_hash = new_password_hash
        user.updated_at = datetime.utcnow()
        
        # Log de auditoria
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            user_id=user.id,
            action='password_change',
            table_name='users',
            record_id=user.id,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({'message': 'Senha alterada com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout do usuário"""
    try:
        current_user_id = get_jwt_identity()
        
        # Log de auditoria
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            user_id=current_user_id,
            action='user_logout',
            table_name='users',
            record_id=current_user_id,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit_log)
        db.session.commit()
        
        return jsonify({'message': 'Logout realizado com sucesso'}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500 