from flask import Blueprint, request, jsonify
from app import db
from models import User, Patient, Professional, Appointment, TelemedicineSession, AuditLog
from datetime import datetime, timedelta
import uuid

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/users', methods=['GET'])
def get_users():
    """Listar usuários do sistema"""
    try:
        # Parâmetros de filtro
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        role = request.args.get('role', '')
        is_active = request.args.get('is_active', '')
        
        # Query base
        query = User.query
        
        # Aplicar filtros
        if role:
            query = query.filter(User.role == role)
        
        if is_active != '':
            query = query.filter(User.is_active == (is_active.lower() == 'true'))
        
        # Paginação
        users = query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        users_data = []
        for user in users.items:
            users_data.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'is_active': user.is_active,
                'created_at': user.created_at.isoformat(),
                'last_login': user.last_login.isoformat() if user.last_login else None
            })
        
        return jsonify({
            'users': users_data,
            'total': users.total,
            'pages': users.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users/<user_id>/toggle-status', methods=['PUT'])
def toggle_user_status(user_id):
    """Ativar/desativar usuário"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        user.is_active = not user.is_active
        user.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': f'Usuário {"ativado" if user.is_active else "desativado"} com sucesso',
            'is_active': user.is_active
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/dashboard', methods=['GET'])
def get_dashboard():
    """Obter dados do dashboard administrativo"""
    try:
        # Estatísticas gerais
        total_patients = Patient.query.count()
        total_professionals = Professional.query.count()
        total_appointments = Appointment.query.count()
        total_telemedicine_sessions = TelemedicineSession.query.count()
        
        # Consultas do dia
        today = datetime.now().date()
        today_appointments = Appointment.query.filter(
            db.func.date(Appointment.appointment_date) == today
        ).count()
        
        # Sessões de telemedicina do dia
        today_telemedicine = TelemedicineSession.query.filter(
            db.func.date(TelemedicineSession.session_date) == today
        ).count()
        
        # Profissionais ativos
        active_professionals = Professional.query.filter_by(is_active=True).count()
        
        # Usuários ativos
        active_users = User.query.filter_by(is_active=True).count()
        
        dashboard_data = {
            'statistics': {
                'total_patients': total_patients,
                'total_professionals': total_professionals,
                'total_appointments': total_appointments,
                'total_telemedicine_sessions': total_telemedicine_sessions,
                'today_appointments': today_appointments,
                'today_telemedicine': today_telemedicine,
                'active_professionals': active_professionals,
                'active_users': active_users
            },
            'date': today.isoformat()
        }
        
        return jsonify(dashboard_data), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/reports/appointments', methods=['GET'])
def get_appointments_report():
    """Relatório de consultas por período"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if not start_date or not end_date:
            return jsonify({'error': 'Data inicial e final são obrigatórias'}), 400
        
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        
        # Consultas no período
        appointments = Appointment.query.filter(
            Appointment.appointment_date >= start,
            Appointment.appointment_date <= end
        ).all()
        
        # Estatísticas por status
        status_stats = {}
        for appointment in appointments:
            status = appointment.status
            if status not in status_stats:
                status_stats[status] = 0
            status_stats[status] += 1
        
        # Estatísticas por profissional
        professional_stats = {}
        for appointment in appointments:
            if appointment.professional:
                prof_name = appointment.professional.full_name
                if prof_name not in professional_stats:
                    professional_stats[prof_name] = 0
                professional_stats[prof_name] += 1
        
        report_data = {
            'period': {
                'start_date': start_date,
                'end_date': end_date
            },
            'total_appointments': len(appointments),
            'status_distribution': status_stats,
            'professional_distribution': professional_stats,
            'appointments': [
                {
                    'id': apt.id,
                    'appointment_date': apt.appointment_date.isoformat(),
                    'status': apt.status,
                    'patient': apt.patient.full_name if apt.patient else 'N/A',
                    'professional': apt.professional.full_name if apt.professional else 'N/A'
                }
                for apt in appointments
            ]
        }
        
        return jsonify(report_data), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/reports/telemedicine', methods=['GET'])
def get_telemedicine_report():
    """Relatório de telemedicina por período"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if not start_date or not end_date:
            return jsonify({'error': 'Data inicial e final são obrigatórias'}), 400
        
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        
        # Sessões no período
        sessions = TelemedicineSession.query.filter(
            TelemedicineSession.session_date >= start,
            TelemedicineSession.session_date <= end
        ).all()
        
        # Estatísticas por status
        status_stats = {}
        for session in sessions:
            status = session.status
            if status not in status_stats:
                status_stats[status] = 0
            status_stats[status] += 1
        
        # Estatísticas por profissional
        professional_stats = {}
        for session in sessions:
            if session.professional:
                prof_name = session.professional.full_name
                if prof_name not in professional_stats:
                    professional_stats[prof_name] = 0
                professional_stats[prof_name] += 1
        
        report_data = {
            'period': {
                'start_date': start_date,
                'end_date': end_date
            },
            'total_sessions': len(sessions),
            'status_distribution': status_stats,
            'professional_distribution': professional_stats,
            'sessions': [
                {
                    'id': session.id,
                    'session_date': session.session_date.isoformat(),
                    'status': session.status,
                    'patient': session.patient.full_name if session.patient else 'N/A',
                    'professional': session.professional.full_name if session.professional else 'N/A'
                }
                for session in sessions
            ]
        }
        
        return jsonify(report_data), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/audit-logs', methods=['GET'])
def get_audit_logs():
    """Obter logs de auditoria"""
    try:
        # Parâmetros de filtro
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        action = request.args.get('action', '')
        user_id = request.args.get('user_id', '')
        
        # Query base
        query = AuditLog.query
        
        # Aplicar filtros
        if action:
            query = query.filter(AuditLog.action == action)
        
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        
        # Ordenar por data mais recente
        query = query.order_by(AuditLog.created_at.desc())
        
        # Paginação
        logs = query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        logs_data = []
        for log in logs.items:
            logs_data.append({
                'id': log.id,
                'action': log.action,
                'table_name': log.table_name,
                'record_id': log.record_id,
                'old_values': log.old_values,
                'new_values': log.new_values,
                'ip_address': log.ip_address,
                'user_agent': log.user_agent,
                'created_at': log.created_at.isoformat()
            })
        
        return jsonify({
            'logs': logs_data,
            'total': logs.total,
            'pages': logs.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/health', methods=['GET'])
def get_system_health():
    """Verificar saúde do sistema"""
    try:
        # Verificar conectividade com banco
        try:
            db.session.execute('SELECT 1')
            database_status = 'healthy'
        except Exception:
            database_status = 'unhealthy'
        
        # Estatísticas do sistema
        system_stats = {
            'database': database_status,
            'total_users': User.query.count(),
            'total_patients': Patient.query.count(),
            'total_professionals': Professional.query.count(),
            'total_appointments': Appointment.query.count(),
            'total_telemedicine_sessions': TelemedicineSession.query.count(),
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify(system_stats), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users/<user_id>', methods=['DELETE'])
def delete_user(user_id):
    """Excluir usuário"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        db.session.delete(user)
        db.session.commit()
        
        return jsonify({'message': 'Usuário excluído com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500 