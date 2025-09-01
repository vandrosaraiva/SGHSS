# 🔧 Código Principal - Sistema SGHSS

Este arquivo contém os trechos principais do código do Sistema de Gestão Hospitalar e de Serviços de Saúde (SGHSS), organizados por funcionalidade.

---

## 🚀 **1. CONFIGURAÇÃO PRINCIPAL (app.py)**

### **Importações e Configurações**
```python
from flask import Flask, request, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_bcrypt import Bcrypt
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'sghss-secret-key-2024')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///sghss.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-2024')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
```

### **Inicialização das Extensões**
```python
# Inicializar extensões
db = SQLAlchemy(app)
migrate = Migrate(app, db)
jwt = JWTManager(app)
bcrypt = Bcrypt(app)
CORS(app)
```

### **Registro de Blueprints**
```python
# Registrar blueprints
from routes.auth import auth_bp
from routes.patients import patients_bp
from routes.professionals import professionals_bp
from routes.appointments import appointments_bp
from routes.telemedicine import telemedicine_bp
from routes.admin import admin_bp

app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(patients_bp, url_prefix='/api/patients')
app.register_blueprint(professionals_bp, url_prefix='/api/professionals')
app.register_blueprint(appointments_bp, url_prefix='/api/appointments')
app.register_blueprint(telemedicine_bp, url_prefix='/api/telemedicine')
app.register_blueprint(admin_bp, url_prefix='/api/admin')
```

---

## 🗄️ **2. MODELOS DE DADOS (models.py)**

### **Classe User - Usuário do Sistema**
```python
class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin, doctor, nurse, patient
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    patient = db.relationship('Patient', backref='user', uselist=False)
    professional = db.relationship('Professional', backref='user', uselist=False)
```

### **Classe Patient - Paciente**
```python
class Patient(db.Model):
    __tablename__ = 'patients'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    cpf = db.Column(db.String(14), unique=True, nullable=True)
    full_name = db.Column(db.String(200), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(10), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)
    emergency_contact = db.Column(db.String(200), nullable=True)
    emergency_phone = db.Column(db.String(20), nullable=True)
    blood_type = db.Column(db.String(5))
    allergies = db.Column(db.Text)
    chronic_conditions = db.Column(db.Text)
    insurance_provider = db.Column(db.String(100))
    insurance_number = db.Column(db.String(50))
    
    # Relacionamentos
    medical_records = db.relationship('MedicalRecord', backref='patient', lazy=True)
    appointments = db.relationship('Appointment', backref='patient', lazy=True)
    telemedicine_sessions = db.relationship('TelemedicineSession', backref='patient', lazy=True)
```

### **Classe Professional - Profissional de Saúde**
```python
class Professional(db.Model):
    __tablename__ = 'professionals'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    cpf = db.Column(db.String(14), unique=True, nullable=True)
    full_name = db.Column(db.String(200), nullable=False)
    crm_coren = db.Column(db.String(20), unique=True, nullable=True)
    specialty = db.Column(db.String(100), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    address = db.Column(db.Text, nullable=True)
    department = db.Column(db.String(100), nullable=True)
    hire_date = db.Column(db.Date, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relacionamentos
    appointments = db.relationship('Appointment', backref='professional', lazy=True)
    medical_records = db.relationship('MedicalRecord', backref='professional', lazy=True)
    telemedicine_sessions = db.relationship('TelemedicineSession', backref='professional', lazy=True)
```

### **Classe Appointment - Consulta**
```python
class Appointment(db.Model):
    __tablename__ = 'appointments'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id = db.Column(db.String(36), db.ForeignKey('patients.id'), nullable=False)
    professional_id = db.Column(db.String(36), db.ForeignKey('professionals.id'), nullable=False)
    appointment_type = db.Column(db.String(50), nullable=False)  # consulta, exame, telemedicina
    appointment_date = db.Column(db.DateTime, nullable=False)
    duration = db.Column(db.Integer, default=30)  # minutos
    status = db.Column(db.String(20), default='scheduled')  # scheduled, confirmed, completed, cancelled
    notes = db.Column(db.Text)
```

---

## 🔐 **3. AUTENTICAÇÃO (routes/auth.py)**

### **Registro de Usuário**
```python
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
        
        return jsonify({
            'message': 'Usuário registrado com sucesso',
            'user_id': user.id,
            'username': user.username,
            'role': user.role
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
```

### **Login de Usuário**
```python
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
```

---

## 👥 **4. GESTÃO DE PACIENTES (routes/patients.py)**

### **Criar Paciente**
```python
@patients_bp.route('', methods=['POST'])
def create_patient():
    """Criar novo paciente"""
    try:
        data = request.get_json()
        
        # Validar dados obrigatórios
        if 'full_name' not in data:
            return jsonify({'error': 'Campo obrigatório: full_name'}), 400
        
        # Verificar se CPF já existe (se fornecido)
        if data.get('cpf') and Patient.query.filter_by(cpf=data['cpf']).first():
            return jsonify({'error': 'CPF já cadastrado'}), 400
        
        # Criar paciente
        patient = Patient(
            id=str(uuid.uuid4()),
            user_id=data.get('user_id', str(uuid.uuid4())),
            cpf=data.get('cpf'),
            full_name=data['full_name'],
            date_of_birth=datetime.strptime(data.get('date_of_birth', '1990-01-01'), '%Y-%m-%d').date() if data.get('date_of_birth') else datetime.now().date(),
            gender=data.get('gender'),
            phone=data.get('phone'),
            address=data.get('address'),
            emergency_contact=data.get('emergency_contact'),
            emergency_phone=data.get('emergency_phone'),
            blood_type=data.get('blood_type'),
            allergies=data.get('allergies'),
            chronic_conditions=data.get('chronic_conditions'),
            insurance_provider=data.get('insurance_provider'),
            insurance_number=data.get('insurance_number')
        )
        
        db.session.add(patient)
        db.session.commit()
        
        return jsonify({
            'message': 'Paciente criado com sucesso',
            'patient_id': patient.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
```

### **Listar Pacientes com Filtros**
```python
@patients_bp.route('', methods=['GET'])
def get_patients():
    """Listar pacientes com filtros"""
    try:
        # Parâmetros de filtro
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search = request.args.get('search', '')
        
        # Query base
        query = Patient.query
        
        # Aplicar filtros
        if search:
            query = query.filter(
                db.or_(
                    Patient.full_name.ilike(f'%{search}%'),
                    Patient.cpf.ilike(f'%{search}%')
                )
            )
        
        # Paginação
        patients = query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        patients_data = []
        for patient in patients.items:
            patients_data.append({
                'id': patient.id,
                'cpf': patient.cpf,
                'full_name': patient.full_name,
                'date_of_birth': patient.date_of_birth.isoformat(),
                'gender': patient.gender,
                'phone': patient.phone,
                'blood_type': patient.blood_type,
                'created_at': patient.created_at.isoformat()
            })
        
        return jsonify({
            'patients': patients_data,
            'total': patients.total,
            'pages': patients.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
```

---

## 📅 **5. GESTÃO DE CONSULTAS (routes/appointments.py)**

### **Criar Consulta**
```python
@appointments_bp.route('', methods=['POST'])
def create_appointment():
    """Criar nova consulta"""
    try:
        data = request.get_json()
        
        # Validar dados obrigatórios
        required_fields = ['patient_id', 'professional_id']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Campo obrigatório: {field}'}), 400
        
        # Verificar se paciente existe
        patient = Patient.query.get(data['patient_id'])
        if not patient:
            return jsonify({'error': 'Paciente não encontrado'}), 404
        
        # Verificar se profissional existe
        professional = Professional.query.get(data['professional_id'])
        if not professional:
            return jsonify({'error': 'Profissional não encontrado'}), 404
        
        # Criar consulta
        appointment = Appointment(
            id=str(uuid.uuid4()),
            patient_id=data['patient_id'],
            professional_id=data['professional_id'],
            appointment_type=data.get('appointment_type', 'consulta'),
            appointment_date=datetime.strptime(data.get('appointment_date', datetime.now().strftime('%Y-%m-%d %H:%M')), '%Y-%m-%d %H:%M') if data.get('appointment_date') else datetime.now(),
            status=data.get('status', 'agendada'),
            notes=data.get('notes', ''),
            duration=data.get('duration', 30)
        )
        
        db.session.add(appointment)
        db.session.commit()
        
        return jsonify({
            'message': 'Consulta criada com sucesso',
            'appointment_id': appointment.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
```

---

## 🗃️ **6. INICIALIZAÇÃO DO BANCO (init_db.py)**

### **Função Principal de Inicialização**
```python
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
```

---

## 🔧 **7. ESTRUTURA DE ARQUIVOS**

```
SGHSS/
├── app.py                 # Aplicação principal e configurações
├── models.py              # Modelos de dados (SQLAlchemy)
├── init_db.py             # Script de inicialização do banco
├── config.env             # Variáveis de ambiente
├── requirements.txt       # Dependências Python
├── routes/                # Rotas da API
│   ├── __init__.py
│   ├── auth.py           # Autenticação e usuários
│   ├── patients.py       # Gestão de pacientes
│   ├── professionals.py  # Gestão de profissionais
│   ├── appointments.py   # Gestão de consultas
│   ├── telemedicine.py   # Telemedicina
│   └── admin.py         # Administração
└── instance/
    └── sghss.db         # Banco de dados SQLite
```

---

## 🚀 **8. COMO EXECUTAR**

### **1. Instalar Dependências**
```bash
pip install -r requirements.txt
```

### **2. Configurar Variáveis de Ambiente**
```bash
# config.env
SECRET_KEY=sua-chave-secreta-aqui
JWT_SECRET_KEY=sua-chave-jwt-aqui
DATABASE_URL=sqlite:///sghss.db
```

### **3. Inicializar Banco de Dados**
```bash
python init_db.py
```

### **4. Executar Aplicação**
```bash
python app.py
```

### **5. Acessar Sistema**
- **URL:** http://localhost:5000
- **API Health:** http://localhost:5000/api/health
- **Admin:** admin / admin123

---

## 📚 **9. PRINCIPAIS FUNCIONALIDADES IMPLEMENTADAS**

✅ **Sistema de Autenticação JWT**
✅ **CRUD de Pacientes**
✅ **CRUD de Profissionais**
✅ **Gestão de Consultas**
✅ **Sistema de Telemedicina**
✅ **Auditoria e Logs**
✅ **API RESTful Completa**
✅ **Validações de Dados**
✅ **Tratamento de Erros**
✅ **Paginação e Filtros**

---

**Desenvolvido por:** Evandro Saraiva Ferreira  
**Instituição:** UNINTER  
**Curso:** Análise e Desenvolvimento de Sistemas