from flask import Blueprint, request, jsonify
from app import db
from models import User, Patient, MedicalRecord, Appointment, AuditLog
from datetime import datetime
import uuid

patients_bp = Blueprint('patients', __name__)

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
        
        # Criar paciente diretamente
        patient = Patient(
            id=str(uuid.uuid4()),
            user_id=data.get('user_id', str(uuid.uuid4())),  # ID temporário se não fornecido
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

@patients_bp.route('/<patient_id>', methods=['GET'])
def get_patient(patient_id):
    """Obter detalhes de um paciente específico"""
    try:
        patient = Patient.query.get(patient_id)
        if not patient:
            return jsonify({'error': 'Paciente não encontrado'}), 404
        
        patient_data = {
            'id': patient.id,
            'cpf': patient.cpf,
            'full_name': patient.full_name,
            'date_of_birth': patient.date_of_birth.isoformat(),
            'gender': patient.gender,
            'phone': patient.phone,
            'address': patient.address,
            'emergency_contact': patient.emergency_contact,
            'emergency_phone': patient.emergency_phone,
            'blood_type': patient.blood_type,
            'allergies': patient.allergies,
            'chronic_conditions': patient.chronic_conditions,
            'insurance_provider': patient.insurance_provider,
            'insurance_number': patient.insurance_number,
            'created_at': patient.created_at.isoformat(),
            'updated_at': patient.updated_at.isoformat()
        }
        
        return jsonify(patient_data), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@patients_bp.route('/<patient_id>', methods=['PUT'])
def update_patient(patient_id):
    """Atualizar dados do paciente"""
    try:
        patient = Patient.query.get(patient_id)
        if not patient:
            return jsonify({'error': 'Paciente não encontrado'}), 404
        
        data = request.get_json()
        
        # Campos que podem ser atualizados
        updatable_fields = ['full_name', 'phone', 'address', 'emergency_contact', 
                           'emergency_phone', 'blood_type', 'allergies', 
                           'chronic_conditions', 'insurance_provider', 'insurance_number']
        
        for field in updatable_fields:
            if field in data:
                if field == 'date_of_birth' and data[field]:
                    setattr(patient, field, datetime.strptime(data[field], '%Y-%m-%d').date())
                else:
                    setattr(patient, field, data[field])
        
        patient.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({'message': 'Paciente atualizado com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@patients_bp.route('/<patient_id>/medical-history', methods=['GET'])
def get_medical_history(patient_id):
    """Obter histórico médico do paciente"""
    try:
        patient = Patient.query.get(patient_id)
        if not patient:
            return jsonify({'error': 'Paciente não encontrado'}), 404
        
        # Buscar registros médicos
        medical_records = MedicalRecord.query.filter_by(patient_id=patient_id).order_by(
            MedicalRecord.created_at.desc()
        ).all()
        
        # Buscar consultas
        appointments = Appointment.query.filter_by(patient_id=patient_id).order_by(
            Appointment.appointment_date.desc()
        ).all()
        
        medical_history = {
            'patient_info': {
                'id': patient.id,
                'full_name': patient.full_name,
                'cpf': patient.cpf,
                'blood_type': patient.blood_type,
                'allergies': patient.allergies,
                'chronic_conditions': patient.chronic_conditions
            },
            'medical_records': [],
            'appointments': []
        }
        
        for record in medical_records:
            medical_history['medical_records'].append({
                'id': record.id,
                'record_type': record.record_type,
                'symptoms': record.symptoms,
                'diagnosis': record.diagnosis,
                'treatment': record.treatment,
                'prescription': record.prescription,
                'notes': record.notes,
                'created_at': record.created_at.isoformat(),
                'professional': {
                    'id': record.professional.id,
                    'name': record.professional.full_name,
                    'specialty': record.professional.specialty
                } if record.professional else None
            })
        
        for appointment in appointments:
            medical_history['appointments'].append({
                'id': appointment.id,
                'appointment_type': appointment.appointment_type,
                'appointment_date': appointment.appointment_date.isoformat(),
                'status': appointment.status,
                'notes': appointment.notes,
                'professional': {
                    'id': appointment.professional.id,
                    'name': appointment.professional.full_name,
                    'specialty': appointment.professional.specialty
                } if appointment.professional else None
            })
        
        return jsonify(medical_history), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@patients_bp.route('/<patient_id>/medical-records', methods=['POST'])
def create_medical_record(patient_id):
    """Criar novo registro médico"""
    try:
        patient = Patient.query.get(patient_id)
        if not patient:
            return jsonify({'error': 'Paciente não encontrado'}), 404
        
        data = request.get_json()
        
        # Criar registro médico
        medical_record = MedicalRecord(
            id=str(uuid.uuid4()),
            patient_id=patient_id,
            professional_id=data.get('professional_id'),
            appointment_id=data.get('appointment_id'),
            record_type='consultation',
            symptoms=data.get('symptoms', ''),
            diagnosis=data.get('diagnosis', ''),
            treatment=data.get('treatment', ''),
            prescription=data.get('prescription', ''),
            notes=data.get('notes', '')
        )
        
        db.session.add(medical_record)
        db.session.commit()
        
        return jsonify({
            'message': 'Registro médico criado com sucesso',
            'record_id': medical_record.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@patients_bp.route('/<patient_id>/medical-records/<record_id>', methods=['DELETE'])
def delete_medical_record(patient_id, record_id):
    """Excluir registro médico"""
    try:
        patient = Patient.query.get(patient_id)
        if not patient:
            return jsonify({'error': 'Paciente não encontrado'}), 404
        
        medical_record = MedicalRecord.query.get(record_id)
        if not medical_record:
            return jsonify({'error': 'Registro médico não encontrado'}), 404
        
        if medical_record.patient_id != patient_id:
            return jsonify({'error': 'Registro médico não pertence a este paciente'}), 400
        
        # Excluir registro
        db.session.delete(medical_record)
        db.session.commit()
        
        return jsonify({'message': 'Registro médico excluído com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@patients_bp.route('/<patient_id>', methods=['DELETE'])
def delete_patient(patient_id):
    """Excluir paciente"""
    try:
        patient = Patient.query.get(patient_id)
        if not patient:
            return jsonify({'error': 'Paciente não encontrado'}), 404
        
        # Excluir paciente e usuário associado
        user_id = patient.user_id
        db.session.delete(patient)
        
        # Excluir usuário se não for usado por outros registros
        user = User.query.get(user_id)
        if user and not Patient.query.filter_by(user_id=user_id).first():
            db.session.delete(user)
        
        db.session.commit()
        
        return jsonify({'message': 'Paciente excluído com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500 