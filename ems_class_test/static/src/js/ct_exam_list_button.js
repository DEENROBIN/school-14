odoo.define('ems_class_test.ct_exam_list_button', function (require) {
    'use strict';


    var ListController = require('web.ListController');
    var core = require('web.core');

    ListController.include({
        renderButtons: function ($node) {
            this._super.apply(this, arguments);

            if (this.modelName !== 'ems.ct.exam' || !this.$buttons) {
                return;
            }

            var self = this;
            // rename & reuse the button (or create a new one if you prefer)
            this.$buttons.find('.o_ct_exam_generate_btn').remove(); // avoid duplicates on re-render

            var $btn = $('<button>', {
                type: 'button',
                class: 'btn btn-primary o_ct_exam_generate_btn',
                text: core._t('Generate CT marks entry records'),
                style: 'margin-left:8px;'
            });

            this.$buttons.append($btn);

            $btn.on('click', function () {
                var ids = self.getSelectedIds ? self.getSelectedIds() : [];
                self.do_action({
                    type: 'ir.actions.act_window',
                    name: core._t('Generate CT marks entry records'),
                    res_model: 'ems.ct.exam.generate.marks.wizard',
                    view_mode: 'form',
                    views: [[false, 'form']],
                    target: 'new',
                    context: {
                        active_model: 'ems.ct.exam',
                        active_ids: ids,
                        active_id: ids.length ? ids[0] : false,
                    },
                });
            });
        },
    });
});
