#!/usr/bin/env python3
"""
Script para inicializar o banco de dados bd_vidaplus
"""

from app import app, db
from models import *
from flask_bcrypt import Bcrypt
from datetime import datetime
import uuid

def init_database():
    """Inicializar banco de dados"""
    with app.app_context():
        # Criar todas as tabelas
        db.create_all()
        print("✅ Tabelas criadas com sucesso!")
        
        # Criar usuário administrador
        bcrypt = Bcrypt()
        
        # Verificar se já existe um admin
        admin = User.query.filter_by(role='admin').first()
        if admin:
            print("✅ Usuário administrador já existe")
        else:
            admin_user = User(
                id=str(uuid.uuid4()),
                username='admin',
                email='admin@sghss.com',
                password_hash=bcrypt.generate_password_hash('admin123').decode('utf-8'),
                role='admin',
                is_active=True
            )
            db.session.add(admin_user)
            db.session.commit()
            print("✅ Usuário administrador criado:")
            print("   Usuário: admin")
            print("   Senha: admin123")
            print("   Email: admin@sghss.com")
        
        print("\n🎉 Banco de dados bd_vidaplus inicializado com sucesso!")
        print("📊 Estatísticas:")
        print(f"   - Usuários: {User.query.count()}")
        print(f"   - Pacientes: {Patient.query.count()}")
        print(f"   - Profissionais: {Professional.query.count()}")
        print(f"   - Consultas: {Appointment.query.count()}")
        print(f"   - Sessões de Telemedicina: {TelemedicineSession.query.count()}")

if __name__ == '__main__':
    init_database() 