odoo.define('op_exam.exam_result_generate_button', function (require) {
    "use strict";
    const ListController = require('web.ListController');
    const viewRegistry = require('web.view_registry');
    const ListView = require('web.ListView');
    const core = require('web.core');

    const ExamResultListController = ListController.extend({
        renderButtons: function ($node) {
            this._super.apply(this, arguments);
            if (this.$buttons) {
                this.$buttons.remove();
            }
            this.$buttons = $('<div/>');

            const $btn = $('<button/>', {
                class: 'btn btn-primary o_list_button_generate_marks',
                text: 'Generate Marks',
                click: () => this._openWizard(),
                style: 'margin-left:8px;'
            });
            this.$buttons.append($btn);

            if ($node) {
                this.$buttons.appendTo($node);
            } else {
                this.$el.find('.o_cp_buttons').append(this.$buttons);
            }
        },

        _openWizard: function () {
            const selectedIds = this.getSelectedIds();
            this.do_action('op_exam.action_exam_result_generate_marks_wizard', {
                additional_context: {
                    active_model: 'exam.result',
                    active_ids: selectedIds,
                }
            });
        },
    });

    const ExamResultListView = ListView.extend({
        config: _.extend({}, ListView.prototype.config, {
            Controller: ExamResultListController,
        })
    });

    viewRegistry.add('exam_result_list_with_generate', ExamResultListView);
});
