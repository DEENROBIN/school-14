// odoo.define('ems_class_test.ct_exam_autowizard', function (require) {
//     "use strict";
//     var FormController = require('web.FormController');
//     var core = require('web.core');
//
//     FormController.include({
//         _onFieldChanged: function (event) {
//             this._super.apply(this, arguments);
//
//             // Only react to class change on our model
//             try {
//                 if (!event || !event.data || !event.data.changes || !('class_id' in event.data.changes)) {
//                     return;
//                 }
//                 var record = this.model.get(this.handle);
//                 if (!record || record.model !== 'ems.ct.exam') {
//                     return;
//                 }
//                 if (this._ems_opening_students_wizard) {
//                     return; // prevent re-entrancy
//                 }
//                 var classVal = event.data.changes.class_id;
//                 var classId = classVal && (classVal.id || (Array.isArray(classVal) ? classVal[0] : classVal));
//                 if (!classId) {
//                     return;
//                 }
//
//                 var openWizard = () => {
//                     this._ems_opening_students_wizard = true;
//                     this.do_action({
//                         type: 'ir.actions.act_window',
//                         name: core._t('Select Students'),
//                         res_model: 'ems.ct.exam.select.students.wizard',
//                         view_mode: 'form',
//                         target: 'new',
//                         context: {
//                             default_exam_id: record.res_id,
//                             active_id: record.res_id,
//                             active_model: 'ems.ct.exam',
//                         },
//                     }).always(() => {
//                         this._ems_opening_students_wizard = false;
//                     });
//                 };
//
//                 // Ensure we have a saved record (res_id) before opening the wizard
//                 if (!record.res_id) {
//                     this.saveRecord(this.handle, { stayInEdit: true }).then(openWizard).guardedCatch(function () {});
//                 } else {
//                     openWizard();
//                 }
//             } catch (e) {
//                 // avoid blocking the UI if anything goes wrong
//                 console.error('ems_class_test: auto wizard failed', e);
//             }
//         },
//     });
// });
