odoo.define('op_school_evaluation.StudentEvaluationButton', function (require) {
    "use strict";

    const ListController = require('web.ListController');
    const ListView = require('web.ListView');
    const viewRegistry = require('web.view_registry');
    const core = require('web.core');
    const QWeb = core.qweb;

    const StudentEvaluationListController = ListController.extend({
        /**
         * Override to add custom button
         */
        renderButtons: function ($node) {
            this._super.apply(this, arguments);

            if (this.$buttons) {
                // Create "Generate Template" button
                const $generateButton = $('<button>', {
                    type: 'button',
                    class: 'btn btn-primary o_list_button_generate_template',
                    text: 'Generate Template',
                });

                // Append to the default buttons area
                this.$buttons.append($generateButton);

                // Add click event
                $generateButton.on('click', this._onGenerateTemplateClick.bind(this));
            }
        },

        /**
         * Click handler for "Generate Template" button
         */
        _onGenerateTemplateClick: function () {
            this.do_notify("Generate Template", "Template generation process started!");

            // Example actions:
            // Reload list
            // this.reload();

            // Or open a wizard:
            // this.do_action('op_school_evaluation.action_generate_template_wizard');
        },
    });

    const StudentEvaluationListView = ListView.extend({
        config: _.extend({}, ListView.prototype.config, {
            Controller: StudentEvaluationListController,
        }),
    });

    viewRegistry.add('student_evaluation_list_view', StudentEvaluationListView);
});
