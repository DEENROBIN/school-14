import datetime

import requests

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class OpAttendanceSheet(models.Model):
    _inherit = 'student.fees.register'

    def get_api_key(self, url='', username='', password=''):
        if not url:
            url = 'http://bulksms.skill.jobs/getkey'
        if not username:
            username = 'C2006884'
        if not password:
            password = 'Opx596XTtV'
        r = requests.get(url="{url}/{username}/{password}".format(url=url, username=username, password=password))
        api_key = r.text.split(':')[1]
        print(api_key)
        return api_key

    def fees_sms(self):
        url = "http://bulksms.skill.jobs/smsapi"
        headers = {
            'Cookie': 'XSRF-TOKEN=eyJpdiI6IklEcnB4bWR0NGthazhGdTNnKzdkT2c9PSIsInZhbHVlIjoiUi9YRFdWWVdyMTc4UFUyby8zc0NXTXFkWXUwQjIyVUs5NzBuczRRQTlwNjVaM3VtSFhRTlNIYjRRVXAwNnhMY2dueFBVUTZPdDBPUEdzb0dnU05UbGxydDhNK0hjMlBKdG0rblEvbkRFTnAxL2VMT3lBYmxiOHdKRjRkZDJjZ0YiLCJtYWMiOiIzMzZmMzNlNTVlNTk4YjhmYmE2MGQwMjFiOTZiNWEwMjY2YjIwNTNjYTlmOTQ3MmU1MGEwYWRjMGFmNzZmZjM5In0%3D; laravel_session=eyJpdiI6Imt6d1Q5N3NuaDdPTGI0WmU1OWh5cmc9PSIsInZhbHVlIjoib0ZzbTNMbHpRS1ZyTHQ4ZHM0Q0NmNkQ5UmpTR3FxU0FNWDVacnB4Y2syRjhPNjBsQXdSWXlUei80aVE3TmpSbzFXZFM3dFQ3UlhkWXVSQUVVMEs2a2NFMWNoc2NRMXE0TThnUGhkME10dGNhalRTWkFadzNGQU03QUcrUERZRTAiLCJtYWMiOiJmZWJlZGQxNzUyMzIyMjY4MzRhOGRjZjNlOTQzNWZiM2JiZDMzMWFjYzBiZjM0YzZmMzM4MzE4ZmNhMzVkZTcxIn0%3D'
        }
        sender_id = "8809612436715"
        message_template = "প্রিয় {student_name}, আপনার {fees_structure} হয় {total}, টাকা."


        for fees in self.line_ids:
            mobile = fees.student_id.mobile
            message = message_template.format(student_name=fees.student_id.name,
                                              fees_structure=fees.fees_structure_id.name,
                                              total=fees.total)

            payload = {
                "api_key": self.get_api_key(),
                "type": "unicode",
                "contacts": mobile,
                "senderid": sender_id,
                "msg": message
            }
            response = requests.get(url, headers=headers, params=payload)
            print(payload)
            print(response.text)

            if mobile:
                mobile = mobile.replace('+', '')
                sms_val = {
                    'sms_type': 'unicode',
                    'contacts': mobile,
                    'message': message,
                    'auto_delete': True
                }
                sms_obj = self.env['skill_jobs.sms'].sudo().create(sms_val)
                send = sms_obj.send()

    # def send_sms(self):
    #     url = "http://bulksms.skill.jobs/smsapi"
    #     headers = {
    #         'Cookie': 'XSRF-TOKEN=eyJpdiI6IklEcnB4bWR0NGthazhGdTNnKzdkT2c9PSIsInZhbHVlIjoiUi9YRFdWWVdyMTc4UFUyby8zc0NXTXFkWXUwQjIyVUs5NzBuczRRQTlwNjVaM3VtSFhRTlNIYjRRVXAwNnhMY2dueFBVUTZPdDBPUEdzb0dnU05UbGxydDhNK0hjMlBKdG0rblEvbkRFTnAxL2VMT3lBYmxiOHdKRjRkZDJjZ0YiLCJtYWMiOiIzMzZmMzNlNTVlNTk4YjhmYmE2MGQwMjFiOTZiNWEwMjY2YjIwNTNjYTlmOTQ3MmU1MGEwYWRjMGFmNzZmZjM5In0%3D; laravel_session=eyJpdiI6Imt6d1Q5N3NuaDdPTGI0WmU1OWh5cmc9PSIsInZhbHVlIjoib0ZzbTNMbHpRS1ZyTHQ4ZHM0Q0NmNkQ5UmpTR3FxU0FNWDVacnB4Y2syRjhPNjBsQXdSWXlUei80aVE3TmpSbzFXZFM3dFQ3UlhkWXVSQUVVMEs2a2NFMWNoc2NRMXE0TThnUGhkME10dGNhalRTWkFadzNGQU03QUcrUERZRTAiLCJtYWMiOiJmZWJlZGQxNzUyMzIyMjY4MzRhOGRjZjNlOTQzNWZiM2JiZDMzMWFjYzBiZjM0YzZmMzM4MzE4ZmNhMzVkZTcxIn0%3D'
    #     }
    #     sender_id = "8809612436715"
    #     message_present = "আপনার সন্তান আজকের ক্লাসে উপস্থিত।"
    #     message_absent = "আপনার সন্তান আজকের ক্লাসে অনুপস্থিত।"
    #     # Iterate over the attendance lines and send SMS to each student
    #     for attendance_line in self.attendance_line:
    #         student = attendance_line.student_id
    #         mobile = student.mobile
    #         message = message_present if attendance_line.present else message_absent
    #
    #         payload = {
    #             "api_key": self.get_api_key(),
    #             "type": "unicode",
    #             "contacts": mobile,
    #             "senderid": sender_id,
    #             "msg": message
    #         }
    #         response = requests.get(url, headers=headers, params=payload)
    #         print(payload)
    #         print(response.text)
    #
    #         if mobile:
    #             mobile = mobile.replace('+', '')
    #             sms_val = {
    #                 'sms_type': 'unicode',
    #                 'contacts': mobile,
    #                 'message': message,
    #                 'auto_delete': True
    #             }
    #             sms_obj = self.env['skill_jobs.sms'].sudo().create(sms_val)
    #             send = sms_obj.send()




