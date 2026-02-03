# -*- coding: utf-8 -*-
import base64
import json
import requests
from datetime import datetime

from odoo import http


class Admission(http.Controller):
    @http.route('/admission/apply', type='http', auth='public', website=True)
    def apply_for_admission(self, **kw):
        application = http.request.env['op.admission']
        departments = http.request.env['op.department'].search([])
        courses = http.request.env['op.course'].search([])
        boards = http.request.env['edu.board'].search([])
        qualifications = http.request.env['edu.qualification'].search([])
        groups = http.request.env['edu.group'].search([])
        countries = http.request.env['res.country'].search([])
        states = http.request.env['res.country.state'].search([])
        titles = http.request.env['res.partner.title'].search([])
        return http.request.render('ems.template_application', {
            'application': application,
            'titles': titles,
            'departments': departments,
            'courses': courses,
            'boards': boards,
            'qualifications': qualifications,
            'groups': groups,
            'countries': countries,
            'states': states,
        })

    # def validate_result_info(self, provided_info, original_info ):
    #     if provided_info.get('name') != original_info.get(''):

    def get_education_result_details(self, exam_name, educational_board, roll_number, year):
        try:
            url = "http://ebapi.teletalk.com.bd/v1.0/ebapi.php"
            headers = {
                "Content-Type": "application/json",
                "APIKEY": "d49c6512c7134fe5c0ce5595873bb7a4",
            }
            data = {
                "commandID": "getDetailsResult",
                "exam": exam_name,
                "board": educational_board,
                "rollNo": roll_number,
                "year": year
            }
            response = requests.get(url=url, headers=headers, data=json.dumps(data))
            if response.status_code == 200 or response.status_code == 201:
                data = response.json()
                # return data
                if int(data.get('responseCode')) == 1 and float(data.get('gpa')) >= 1:
                    return True
                else:
                    return False
            else:
                return False

        except:
            pass

    @http.route('/onchange-faculty', type='http', auth='public', website=True)
    def onchange_faculty(self, **kw):
        faculty_id = int(kw.get('faculty_id'))
        departments = http.request.env['op.department'].search([('faculty_id', '=', faculty_id)])
        data = {
            "departments": [{"id": obj.id, "name": obj.name} for obj in departments]
        }
        return json.dumps(data)

    @http.route('/create/application', type='http', auth='public', website=True)
    def create_application(self, **kw):
        # title = kw.get('title')
        # first_name = kw.get('first_name')
        # middle_name = kw.get('middle_name')
        # last_name = kw.get('last_name')
        # image = kw.get('image')
        # faculty_id = kw.get('faculty_id')
        # department_id = kw.get('department_id')
        # gender = kw.get('gender')
        # email = kw.get('email')
        # mobile = kw.get('mobile')
        # birth_date = kw.get('birth_date')
        # blood_group = kw.get('blood_group')
        # nationality = kw.get('nationality')
        # family_business = kw.get('family_business')
        # family_income = kw.get('family_income')
        # street = kw.get('street')
        # street2 = kw.get('street2')
        # city = kw.get('city')
        # state_id = kw.get('state_id')
        # zip = kw.get('zip')
        # country_id = kw.get('country_id')
        # p_street = kw.get('p_street')
        # p_street2 = kw.get('p_street2')
        # p_city = kw.get('p_city')
        # p_state_id = kw.get('p_state_id')
        # p_zip = kw.get('p_zip')
        # p_country_id = kw.get('p_country_id')

        qualification_id = kw.get('qualification_id')
        board_id = kw.get('board_id')
        group_id = kw.get('group_id')
        passing_year = kw.get('passing_year')
        roll_no = kw.get('roll_no')
        result = kw.get('result')

        del kw['qualification_id']
        del kw['board_id']
        del kw['group_id']
        del kw['passing_year']
        del kw['roll_no']
        del kw['result']

        response = {
            "status": False,
            "message": ''
        }

        qualification_obj = http.request.env['edu.qualification'].browse(int(qualification_id))
        board_obj = http.request.env['edu.board'].browse(int(board_id))
        if qualification_obj.is_required_validation:
            is_valid_education_info = self.get_education_result_details(exam_name=qualification_obj.technical_name, educational_board=board_obj.technical_name, roll_number=kw.get('roll_no'), year=kw.get('passing_year'))
            if not is_valid_education_info:
                response.update({
                    "status": False,
                    "message": 'Your Educational Information Is Not Valid'
                })
                return json.dumps(response)
        name = "%s %s %s" % (kw.get('first_name'), kw.get('middle_name'), kw.get('last_name')) if kw.get('middle_name') else "%s %s" % (kw.get('first_name'), kw.get('last_name'))
        application_number = http.request.env['ir.sequence'].next_by_code('op.admission')
        if kw.get('image'):
            kw.update({
                'image': base64.b64encode(kw.get('image').read())
            })
        kw.update({
            'name': name,
            'application_number': application_number,
            'prev_edu_info_ids': [[0, False, {
                'qualification_id': qualification_id,
                'board_id': board_id,
                'group_id': group_id,
                'passing_year': passing_year,
                'roll_no': roll_no,
                'result': result,
            }]],
            # 'application_date': str(datetime.now())
        })
        application = http.request.env['op.admission'].sudo().create(kw)
        if application:
            response.update({
                "status": True,
                "message": 'Thanks! Your Application Has Been Created Successfully.'
            })
            return json.dumps(response)
        else:
            response.update({
                "status": False,
                "message": 'Sorry, Some problem occurred. Please try again later.'
            })
            return json.dumps(response)
