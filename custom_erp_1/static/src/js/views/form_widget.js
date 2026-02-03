odoo.define('your_module.form_widgets', function (require) {
    "use strict";

    var core = require('web.core');
    var common = require('web.form_common');
    var _t = core._t;
    var QWeb = core.qweb;
    var Field_YourName_BooleanButton = common.AbstractField.extend({
        className: 'o_stat_info',
        init: function () {
            this._super.apply(this, arguments);
            switch (this.options["terminology"]) {
                case "Archive":
                    this.string_true = _t("Alumni");
                    this.hover_true = _t("Alumni");
                    this.string_false = _t("Student");
                    this.hover_false = _t("Student");
                    break;
                default:
                    this.string_true = _t("On");
                    this.hover_true = _t("Switch Off");
                    this.string_false = _t("Off");
                    this.hover_false = _t("Switch On");
            }
        },
        render_value: function () {
            this._super();
            this.$el.html(QWeb.render("BooleanButton", {widget: this}));
        },
        is_false: function () {
            return false;
        },
    });
    core.form_widget_registry
        .add('button', Field_YourName_BooleanButton);
});