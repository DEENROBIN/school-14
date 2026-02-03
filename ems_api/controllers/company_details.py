from odoo import http
from odoo.http import request

class YourApiController(http.Controller):


    def _generate_image_path(self, model, id, field):
        base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
        path = "{}/web/image?model={}&id={}&field={}".format(base_url, model, str(id), field)
        return path

    @http.route('/api/company_info', type='json', auth='public', methods=['GET'])
    def get_company_info(self):
        company = request.env.company

        # Ensure city and country are objects with a 'name' attribute or handle them as strings
        city_name = company.city.name if hasattr(company.city, 'name') else (
            company.city if isinstance(company.city, str) else '')
        country_name = company.country_id.name if hasattr(company.country_id, 'name') else (
            company.country_id if isinstance(company.country_id, str) else '')
        location = f"{city_name}, {country_name}".strip(', ')

        # Generate the image URL
        image_url = self._generate_image_path(model='res.company', id=company.id, field='logo')
        return {
            'name': company.name,
            'location': location,
            'logo_url': image_url,
        }
