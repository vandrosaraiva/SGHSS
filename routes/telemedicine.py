from flask import Blueprint, request, jsonify
from app import db
from models import TelemedicineSession, Patient, Professional, AuditLog
from datetime import datetime
import uuid

telemedicine_bp = Blueprint('telemedicine', __name__)

@telemedicine_bp.route('', methods=['POST'])
def create_telemedicine_session():
    """Criar nova sessão de telemedicina"""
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
        
        # Criar sessão de telemedicina
        session = TelemedicineSession(
            id=str(uuid.uuid4()),
            patient_id=data['patient_id'],
            professional_id=data['professional_id'],
            session_type=data.get('session_type', 'consulta'),
            session_date=datetime.strptime(data.get('session_date', datetime.now().strftime('%Y-%m-%d %H:%M')), '%Y-%m-%d %H:%M') if data.get('session_date') else datetime.now(),
            status=data.get('status', 'agendada'),
            meeting_url=data.get('meeting_url', ''),
            notes=data.get('notes', ''),
            duration=data.get('duration', 30)
        )
        
        db.session.add(session)
        db.session.commit()
        
        return jsonify({
            'message': 'Sessão de telemedicina criada com sucesso',
            'session_id': session.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@telemedicine_bp.route('', methods=['GET'])
def get_telemedicine_sessions():
    """Listar sessões de telemedicina com filtros"""
    try:
        # Parâmetros de filtro
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status', '')
        patient_id = request.args.get('patient_id', '')
        professional_id = request.args.get('professional_id', '')
        
        # Query base
        query = TelemedicineSession.query
        
        # Aplicar filtros
        if status:
            query = query.filter(TelemedicineSession.status == status)
        
        if patient_id:
            query = query.filter(TelemedicineSession.patient_id == patient_id)
        
        if professional_id:
            query = query.filter(TelemedicineSession.professional_id == professional_id)
        
        # Paginação
        sessions = query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        sessions_data = []
        for session in sessions.items:
            sessions_data.append({
                'id': session.id,
                'session_type': session.session_type,
                'session_date': session.session_date.isoformat(),
                'status': session.status,
                'duration': session.duration,
                'meeting_url': session.meeting_url,
                'notes': session.notes,
                'patient': {
                    'id': session.patient.id,
                    'full_name': session.patient.full_name
                } if session.patient else None,
                'professional': {
                    'id': session.professional.id,
                    'full_name': session.professional.full_name,
                    'specialty': session.professional.specialty
                } if session.professional else None,
                'created_at': session.created_at.isoformat()
            })
        
        return jsonify({
            'sessions': sessions_data,
            'total': sessions.total,
            'pages': sessions.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@telemedicine_bp.route('/<session_id>', methods=['GET'])
def get_telemedicine_session(session_id):
    """Obter detalhes de uma sessão específica"""
    try:
        session = TelemedicineSession.query.get(session_id)
        if not session:
            return jsonify({'error': 'Sessão não encontrada'}), 404
        
        session_data = {
            'id': session.id,
            'session_type': session.session_type,
            'session_date': session.session_date.isoformat(),
            'status': session.status,
            'duration': session.duration,
            'meeting_url': session.meeting_url,
            'notes': session.notes,
            'patient': {
                'id': session.patient.id,
                'full_name': session.patient.full_name,
                'cpf': session.patient.cpf,
                'phone': session.patient.phone
            } if session.patient else None,
            'professional': {
                'id': session.professional.id,
                'full_name': session.professional.full_name,
                'specialty': session.professional.specialty,
                'crm_coren': session.professional.crm_coren
            } if session.professional else None,
            'created_at': session.created_at.isoformat(),
            'updated_at': session.updated_at.isoformat()
        }
        
        return jsonify(session_data), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@telemedicine_bp.route('/<session_id>', methods=['PUT'])
def update_telemedicine_session(session_id):
    """Atualizar dados da sessão"""
    try:
        session = TelemedicineSession.query.get(session_id)
        if not session:
            return jsonify({'error': 'Sessão não encontrada'}), 404
        
        data = request.get_json()
        
        # Campos que podem ser atualizados
        updatable_fields = ['session_type', 'session_date', 'status', 'meeting_url', 'notes', 'duration']
        
        for field in updatable_fields:
            if field in data:
                if field == 'session_date' and data[field]:
                    setattr(session, field, datetime.strptime(data[field], '%Y-%m-%d %H:%M'))
                else:
                    setattr(session, field, data[field])
        
        session.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({'message': 'Sessão atualizada com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@telemedicine_bp.route('/<session_id>/start', methods=['PUT'])
def start_telemedicine_session(session_id):
    """Iniciar sessão de telemedicina"""
    try:
        session = TelemedicineSession.query.get(session_id)
        if not session:
            return jsonify({'error': 'Sessão não encontrada'}), 404
        
        if session.status != 'agendada':
            return jsonify({'error': 'Sessão não pode ser iniciada'}), 400
        
        session.status = 'em_andamento'
        session.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({'message': 'Sessão iniciada com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@telemedicine_bp.route('/<session_id>/complete', methods=['PUT'])
def complete_telemedicine_session(session_id):
    """Finalizar sessão de telemedicina"""
    try:
        session = TelemedicineSession.query.get(session_id)
        if not session:
            return jsonify({'error': 'Sessão não encontrada'}), 404
        
        if session.status != 'em_andamento':
            return jsonify({'error': 'Sessão não pode ser finalizada'}), 400
        
        session.status = 'concluida'
        session.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({'message': 'Sessão finalizada com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@telemedicine_bp.route('/<session_id>', methods=['DELETE'])
def delete_telemedicine_session(session_id):
    """Excluir sessão de telemedicina"""
    try:
        session = TelemedicineSession.query.get(session_id)
        if not session:
            return jsonify({'error': 'Sessão não encontrada'}), 404
        
        db.session.delete(session)
        db.session.commit()
        
        return jsonify({'message': 'Sessão excluída com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500 