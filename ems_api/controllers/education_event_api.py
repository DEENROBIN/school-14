from odoo import http
from odoo.http import request

class AuthController(http.Controller):


    @http.route('/api/education/events/student/<string:pid>', type='json', auth='public', methods=['GET'], csrf=False)
    def get_student_events(self, **kw):
        """
        Return all Education Event records where teacher_student = 'student',
        including attached files/images.
        """

        # 1️⃣ Fetch only events for students
        events = request.env['education.event'].sudo().search([
            ('teacher_student', '=', 'student')
        ], order='start_date asc')

        if not events:
            return {'message': 'No events found for students.'}

        # 2️⃣ Prepare clean JSON structure
        event_list = []
        for event in events:
            # Fetch attachments (files/images) linked to this event
            attachments = request.env['ir.attachment'].sudo().search([
                ('res_model', '=', 'education.event'),
                ('res_id', '=', event.id)
            ])

            attachment_data = []
            for att in attachments:
                attachment_data.append({
                    'id': att.id,
                    'name': att.name,
                    'mimetype': att.mimetype,
                    'type': 'image' if att.mimetype and att.mimetype.startswith('image/') else 'file',
                    'url': f'/web/content/{att.id}?download=true',  # Direct download URL
                })

            event_list.append({
                'id': event.id,
                'title': event.title or '',
                'event_type': event.event_type or '',
                'priority': event.priority or '',
                'state': event.state or '',
                'agenda': event.agenda or '',
                'academic_year': event.academic_year_id.display_name if event.academic_year_id else '',
                'start_date': str(event.start_date or ''),
                'end_date': str(event.end_date or ''),
                'attachments': attachment_data,  # 👈 Added attachment list
            })

        # 3️⃣ Return response
        return {
            'total_events': len(event_list),
            'events': event_list
        }
