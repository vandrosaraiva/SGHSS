# 🏥 SGHSS - Sistema de Gestão Hospitalar e Saúde

**Desenvolvido por:** Evandro Saraiva Ferreira  
**RU:** 4410387  
**Instituição:** UNINTER

Sistema simplificado para gestão de pacientes, profissionais e consultas médicas.

## 🚀 Como Executar

### 1. Instalar Dependências
```bash
pip install -r requirements.txt
```

### 2. Inicializar Banco de Dados
```bash
python init_db.py
```

### 3. Executar o Servidor
```bash
python run.py
```

O servidor estará disponível em: `http://localhost:5000`

## 📋 Funcionalidades

- 🔐 **Autenticação** - Login de administrador
- 👥 **Pacientes** - CRUD completo de pacientes
- 👨‍⚕️ **Profissionais** - CRUD completo de profissionais de saúde
- 📅 **Consultas** - CRUD completo de consultas médicas

## 🧪 Testes

Use a collection Postman `SGHSS_CRUD_Simples.json` para testar todas as funcionalidades.

**Status dos Testes:** ✅ **100% Aprovado**

## 📁 Estrutura do Projeto

```
SGHSS/
├── app.py                 # Aplicação Flask
├── models.py              # Modelos do banco de dados
├── routes/                # Rotas da API
│   ├── auth.py           # Autenticação
│   ├── patients.py       # Pacientes
│   ├── professionals.py  # Profissionais
│   └── appointments.py   # Consultas
├── README.md             # Documentação
├── IDENTIFICACAO.md      # Identificação do aluno
├── requirements.txt      # Dependências Python
├── config.env           # Configurações
├── init_db.py           # Inicialização do banco
└── run.py               # Inicialização
```

## 🔧 Tecnologias

- **Flask** - Framework web
- **SQLAlchemy** - ORM para banco de dados
- **SQLite** - Banco de dados
- **JWT** - Autenticação
- **Postman** - Testes da API

## 👤 Usuário Padrão

- **Username**: `admin`
- **Password**: `admin123`

## 📊 Endpoints Principais

- `POST /api/auth/login` - Login
- `GET /api/patients` - Listar pacientes
- `POST /api/patients` - Criar paciente
- `GET /api/professionals` - Listar profissionais
- `POST /api/professionals` - Criar profissional
- `GET /api/appointments` - Listar consultas
- `POST /api/appointments` - Criar consulta

## 🎯 Status do Projeto

✅ **100% Funcional** - Todos os testes aprovados  
✅ **CRUD Completo** - Todas as operações funcionando  
✅ **API RESTful** - Endpoints bem estruturados  
✅ **Autenticação Segura** - JWT implementado  
✅ **Documentado** - Guias e documentação completa  
✅ **Testado** - Collection Postman com 100% de aprovação
