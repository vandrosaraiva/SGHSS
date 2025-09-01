from flask import Blueprint, request, jsonify
from app import db
from models import Appointment, Patient, Professional, AuditLog
from datetime import datetime
import uuid

appointments_bp = Blueprint('appointments', __name__)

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

@appointments_bp.route('', methods=['GET'])
def get_appointments():
    """Listar consultas com filtros"""
    try:
        # Parâmetros de filtro
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status', '')
        patient_id = request.args.get('patient_id', '')
        professional_id = request.args.get('professional_id', '')
        
        # Query base
        query = Appointment.query
        
        # Aplicar filtros
        if status:
            query = query.filter(Appointment.status == status)
        
        if patient_id:
            query = query.filter(Appointment.patient_id == patient_id)
        
        if professional_id:
            query = query.filter(Appointment.professional_id == professional_id)
        
        # Paginação
        appointments = query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        appointments_data = []
        for appointment in appointments.items:
            appointments_data.append({
                'id': appointment.id,
                'appointment_type': appointment.appointment_type,
                'appointment_date': appointment.appointment_date.isoformat(),
                'status': appointment.status,
                'duration': appointment.duration,
                'notes': appointment.notes,
                'patient': {
                    'id': appointment.patient.id,
                    'full_name': appointment.patient.full_name
                } if appointment.patient else None,
                'professional': {
                    'id': appointment.professional.id,
                    'full_name': appointment.professional.full_name,
                    'specialty': appointment.professional.specialty
                } if appointment.professional else None,
                'created_at': appointment.created_at.isoformat()
            })
        
        return jsonify({
            'appointments': appointments_data,
            'total': appointments.total,
            'pages': appointments.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@appointments_bp.route('/<appointment_id>', methods=['GET'])
def get_appointment(appointment_id):
    """Obter detalhes de uma consulta específica"""
    try:
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return jsonify({'error': 'Consulta não encontrada'}), 404
        
        appointment_data = {
            'id': appointment.id,
            'appointment_type': appointment.appointment_type,
            'appointment_date': appointment.appointment_date.isoformat(),
            'status': appointment.status,
            'duration': appointment.duration,
            'notes': appointment.notes,
            'patient': {
                'id': appointment.patient.id,
                'full_name': appointment.patient.full_name,
                'cpf': appointment.patient.cpf,
                'phone': appointment.patient.phone
            } if appointment.patient else None,
            'professional': {
                'id': appointment.professional.id,
                'full_name': appointment.professional.full_name,
                'specialty': appointment.professional.specialty,
                'crm_coren': appointment.professional.crm_coren
            } if appointment.professional else None,
            'created_at': appointment.created_at.isoformat(),
            'updated_at': appointment.updated_at.isoformat()
        }
        
        return jsonify(appointment_data), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@appointments_bp.route('/<appointment_id>', methods=['PUT'])
def update_appointment(appointment_id):
    """Atualizar dados da consulta"""
    try:
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return jsonify({'error': 'Consulta não encontrada'}), 404
        
        data = request.get_json()
        
        # Campos que podem ser atualizados
        updatable_fields = ['appointment_type', 'appointment_date', 'status', 'notes', 'duration']
        
        for field in updatable_fields:
            if field in data:
                if field == 'appointment_date' and data[field]:
                    setattr(appointment, field, datetime.strptime(data[field], '%Y-%m-%d %H:%M'))
                else:
                    setattr(appointment, field, data[field])
        
        appointment.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({'message': 'Consulta atualizada com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@appointments_bp.route('/today', methods=['GET'])
def get_today_appointments():
    """Obter consultas do dia"""
    try:
        today = datetime.now().date()
        
        appointments = Appointment.query.filter(
            db.func.date(Appointment.appointment_date) == today
        ).order_by(Appointment.appointment_date.asc()).all()
        
        appointments_data = []
        for appointment in appointments:
            appointments_data.append({
                'id': appointment.id,
                'appointment_type': appointment.appointment_type,
                'appointment_date': appointment.appointment_date.isoformat(),
                'status': appointment.status,
                'duration': appointment.duration,
                'patient': {
                    'id': appointment.patient.id,
                    'full_name': appointment.patient.full_name
                } if appointment.patient else None,
                'professional': {
                    'id': appointment.professional.id,
                    'full_name': appointment.professional.full_name,
                    'specialty': appointment.professional.specialty
                } if appointment.professional else None
            })
        
        return jsonify({
            'date': today.isoformat(),
            'appointments': appointments_data,
            'total': len(appointments_data)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@appointments_bp.route('/<appointment_id>', methods=['DELETE'])
def delete_appointment(appointment_id):
    """Excluir consulta"""
    try:
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return jsonify({'error': 'Consulta não encontrada'}), 404
        
        db.session.delete(appointment)
        db.session.commit()
        
        return jsonify({'message': 'Consulta excluída com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500 