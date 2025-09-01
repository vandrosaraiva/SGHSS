#!/usr/bin/env python3
"""
Script de inicialização do SGHSS
Sistema de Gestão Hospitalar e de Serviços de Saúde
"""

import os
import sys
from app import app, db

def create_admin_user():
    """Criar usuário administrador padrão se não existir"""
    from models import User
    from flask_bcrypt import Bcrypt
    
    bcrypt = Bcrypt()
    
    # Verificar se já existe um admin
    admin = User.query.filter_by(role='admin').first()
    if admin:
        print("✅ Usuário administrador já existe")
        return
    
    # Criar usuário admin padrão
    admin_user = User(
        username='admin',
        email='admin@sghss.com',
        password_hash=bcrypt.generate_password_hash('admin123').decode('utf-8'),
        role='admin'
    )
    
    db.session.add(admin_user)
    db.session.commit()
    
    print("✅ Usuário administrador criado:")
    print("   Usuário: admin")
    print("   Senha: admin123")
    print("   Email: admin@sghss.com")

def main():
    """Função principal"""
    print("🏥 SGHSS - Sistema de Gestão Hospitalar")
    print("=" * 50)
    
    try:
        # Criar tabelas do banco
        with app.app_context():
            db.create_all()
            print("✅ Banco de dados inicializado")
            
            # Criar usuário admin
            create_admin_user()
        
        print("\n🚀 Iniciando servidor...")
        print("📱 Interface web: http://localhost:5000")
        print("🔌 API REST: http://localhost:5000/api")
        print("📊 Health Check: http://localhost:5000/api/health")
        print("\n💡 Para testar no Postman:")
        print("   1. Faça login com admin/admin123")
        print("   2. Use o token JWT retornado")
        print("   3. Teste os endpoints da API")
        print("\n⏹️  Pressione Ctrl+C para parar")
        print("=" * 50)
        
        # Executar aplicação
        app.run(
            debug=True,
            host='0.0.0.0',
            port=5000,
            use_reloader=True
        )
        
    except KeyboardInterrupt:
        print("\n\n🛑 Servidor parado pelo usuário")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Erro ao inicializar: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main() 