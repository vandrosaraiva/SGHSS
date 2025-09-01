from flask import Blueprint, request, jsonify
from app import db
from models import User, Professional, Appointment, AuditLog
from datetime import datetime
import uuid

professionals_bp = Blueprint('professionals', __name__)

@professionals_bp.route('', methods=['POST'])
def create_professional():
    """Criar novo profissional de saúde"""
    try:
        data = request.get_json()
        
        # Validar dados obrigatórios
        if 'full_name' not in data:
            return jsonify({'error': 'Campo obrigatório: full_name'}), 400
        
        # Verificar se CRM/COREN já existe (se fornecido)
        if data.get('crm_coren') and Professional.query.filter_by(crm_coren=data['crm_coren']).first():
            return jsonify({'error': 'CRM/COREN já cadastrado'}), 400
        
        # Criar profissional diretamente
        professional = Professional(
            id=str(uuid.uuid4()),
            user_id=data.get('user_id', str(uuid.uuid4())),  # ID temporário se não fornecido
            cpf=data.get('cpf'),
            crm_coren=data.get('crm_coren'),
            full_name=data['full_name'],
            specialty=data.get('specialty'),
            phone=data.get('phone'),
            address=data.get('address'),
            email=data.get('email'),
            department=data.get('department'),
            hire_date=datetime.strptime(data.get('hire_date', datetime.now().strftime('%Y-%m-%d')), '%Y-%m-%d').date() if data.get('hire_date') else datetime.now().date(),
            is_active=data.get('is_active', True)
        )
        
        db.session.add(professional)
        db.session.commit()
        
        return jsonify({
            'message': 'Profissional criado com sucesso',
            'professional_id': professional.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@professionals_bp.route('', methods=['GET'])
def get_professionals():
    """Listar profissionais com filtros"""
    try:
        # Parâmetros de filtro
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search = request.args.get('search', '')
        specialty = request.args.get('specialty', '')
        
        # Query base
        query = Professional.query
        
        # Aplicar filtros
        if search:
            query = query.filter(
                db.or_(
                    Professional.full_name.ilike(f'%{search}%'),
                    Professional.crm_coren.ilike(f'%{search}%'),
                    Professional.specialty.ilike(f'%{search}%')
                )
            )
        
        if specialty:
            query = query.filter(Professional.specialty.ilike(f'%{specialty}%'))
        
        # Paginação
        professionals = query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        professionals_data = []
        for professional in professionals.items:
            professionals_data.append({
                'id': professional.id,
                'crm_coren': professional.crm_coren,
                'full_name': professional.full_name,
                'specialty': professional.specialty,
                'department': professional.department,
                'phone': professional.phone,
                'email': professional.email,
                'is_active': professional.is_active,
                'created_at': professional.created_at.isoformat()
            })
        
        return jsonify({
            'professionals': professionals_data,
            'total': professionals.total,
            'pages': professionals.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@professionals_bp.route('/<professional_id>', methods=['GET'])
def get_professional(professional_id):
    """Obter detalhes de um profissional específico"""
    try:
        professional = Professional.query.get(professional_id)
        if not professional:
            return jsonify({'error': 'Profissional não encontrado'}), 404
        
        professional_data = {
            'id': professional.id,
            'cpf': professional.cpf,
            'crm_coren': professional.crm_coren,
            'full_name': professional.full_name,
            'specialty': professional.specialty,
            'phone': professional.phone,
            'address': professional.address,
            'email': professional.email,
            'department': professional.department,
            'hire_date': professional.hire_date.isoformat(),
            'is_active': professional.is_active,
            'created_at': professional.created_at.isoformat(),
            'updated_at': professional.updated_at.isoformat()
        }
        
        return jsonify(professional_data), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@professionals_bp.route('/<professional_id>', methods=['PUT'])
def update_professional(professional_id):
    """Atualizar dados do profissional"""
    try:
        professional = Professional.query.get(professional_id)
        if not professional:
            return jsonify({'error': 'Profissional não encontrado'}), 404
        
        data = request.get_json()
        
        # Campos que podem ser atualizados
        updatable_fields = ['full_name', 'specialty', 'phone', 'address', 
                           'email', 'department', 'is_active']
        
        for field in updatable_fields:
            if field in data:
                if field == 'hire_date' and data[field]:
                    setattr(professional, field, datetime.strptime(data[field], '%Y-%m-%d').date())
                else:
                    setattr(professional, field, data[field])
        
        professional.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({'message': 'Profissional atualizado com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@professionals_bp.route('/<professional_id>/schedule', methods=['GET'])
def get_professional_schedule(professional_id):
    """Obter agenda do profissional"""
    try:
        professional = Professional.query.get(professional_id)
        if not professional:
            return jsonify({'error': 'Profissional não encontrado'}), 404
        
        # Buscar consultas do profissional
        appointments = Appointment.query.filter_by(professional_id=professional_id).order_by(
            Appointment.appointment_date.asc()
        ).all()
        
        schedule_data = {
            'professional': {
                'id': professional.id,
                'full_name': professional.full_name,
                'specialty': professional.specialty
            },
            'appointments': []
        }
        
        for appointment in appointments:
            schedule_data['appointments'].append({
                'id': appointment.id,
                'appointment_type': appointment.appointment_type,
                'appointment_date': appointment.appointment_date.isoformat(),
                'status': appointment.status,
                'patient': {
                    'id': appointment.patient.id,
                    'full_name': appointment.patient.full_name
                } if appointment.patient else None,
                'notes': appointment.notes
            })
        
        return jsonify(schedule_data), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@professionals_bp.route('/<professional_id>/availability', methods=['GET'])
def get_professional_availability(professional_id):
    """Verificar disponibilidade do profissional para agendamento"""
    try:
        professional = Professional.query.get(professional_id)
        if not professional:
            return jsonify({'error': 'Profissional não encontrado'}), 404
        
        # Parâmetros
        date = request.args.get('date')
        if not date:
            return jsonify({'error': 'Data é obrigatória'}), 400
        
        target_date = datetime.strptime(date, '%Y-%m-%d')
        
        # Horários de trabalho (8h às 18h)
        work_start = 8
        work_end = 18
        appointment_duration = 30  # minutos
        
        # Buscar consultas já agendadas para a data
        existing_appointments = Appointment.query.filter(
            Appointment.professional_id == professional_id,
            db.func.date(Appointment.appointment_date) == target_date.date(),
            Appointment.status.in_(['scheduled', 'confirmed'])
        ).all()
        
        # Criar slots de horário
        time_slots = []
        current_time = target_date.replace(hour=work_start, minute=0, second=0, microsecond=0)
        end_time = target_date.replace(hour=work_end, minute=0, second=0, microsecond=0)
        
        while current_time < end_time:
            slot_end = current_time + timedelta(minutes=appointment_duration)
            
            # Verificar se o horário está disponível
            is_available = True
            for appointment in existing_appointments:
                appointment_end = appointment.appointment_date + timedelta(minutes=appointment.duration)
                if (current_time < appointment_end and slot_end > appointment.appointment_date):
                    is_available = False
                    break
            
            time_slots.append({
                'start_time': current_time.isoformat(),
                'end_time': slot_end.isoformat(),
                'is_available': is_available
            })
            
            current_time = slot_end
        
        return jsonify({
            'professional': {
                'id': professional.id,
                'name': professional.full_name,
                'specialty': professional.specialty
            },
            'date': date,
            'time_slots': time_slots
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@professionals_bp.route('/<professional_id>/patients', methods=['GET'])
def get_professional_patients(professional_id):
    """Obter lista de pacientes atendidos pelo profissional"""
    try:
        professional = Professional.query.get(professional_id)
        if not professional:
            return jsonify({'error': 'Profissional não encontrado'}), 404
        
        # Buscar pacientes únicos atendidos
        patients_query = db.session.query(Patient).join(
            MedicalRecord, Patient.id == MedicalRecord.patient_id
        ).filter(
            MedicalRecord.professional_id == professional_id
        ).distinct()
        
        patients = patients_query.all()
        
        patients_data = []
        for patient in patients:
            # Contar atendimentos
            appointment_count = Appointment.query.filter_by(
                professional_id=professional_id,
                patient_id=patient.id
            ).count()
            
            # Último atendimento
            last_appointment = Appointment.query.filter_by(
                professional_id=professional_id,
                patient_id=patient.id
            ).order_by(Appointment.appointment_date.desc()).first()
            
            patients_data.append({
                'id': patient.id,
                'full_name': patient.full_name,
                'cpf': patient.cpf,
                'phone': patient.phone,
                'appointment_count': appointment_count,
                'last_appointment': last_appointment.appointment_date.isoformat() if last_appointment else None
            })
        
        return jsonify({
            'professional': {
                'id': professional.id,
                'name': professional.full_name,
                'specialty': professional.specialty
            },
            'patients': patients_data,
            'total_patients': len(patients_data)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@professionals_bp.route('/<professional_id>', methods=['DELETE'])
def delete_professional(professional_id):
    """Excluir profissional"""
    try:
        professional = Professional.query.get(professional_id)
        if not professional:
            return jsonify({'error': 'Profissional não encontrado'}), 404
        
        # Excluir profissional e usuário associado
        user_id = professional.user_id
        db.session.delete(professional)
        
        # Excluir usuário se não for usado por outros registros
        user = User.query.get(user_id)
        if user and not Professional.query.filter_by(user_id=user_id).first():
            db.session.delete(user)
        
        db.session.commit()
        
        return jsonify({'message': 'Profissional excluído com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500 