# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from datetime import date
from odoo.exceptions import ValidationError, UserError
import base64, csv
from io import StringIO, BytesIO

try:
    import openpyxl  # for XLSX
except Exception:
    openpyxl = None

class CtExam(models.Model):
    _name = "ems.ct.exam"
    _description = "CT Exam"
    _order = "date desc,id desc"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    date = fields.Date(
        string="Exam Date",
        required=True,
        default=lambda self: date.today(),
        help="Date of the CT exam",
    )
    academic_year_id = fields.Many2one(
        "academic.year", string="Academic Year", required=True, help="Select Academic Year"
    )
    class_id = fields.Many2one(
        "op.class", string="Class", required=True, help="Class for which this CT exam is scheduled"
    )
    subject_id = fields.Many2one(
        "op.subject", string="Subject", required=True, help="Subject for the CT exam"
    )
    name = fields.Char(string="Name", compute="_compute_name", store=True, index=True, readonly=True)

    @api.depends("class_id", "subject_id", "date", "academic_year_id")
    def _compute_name(self):
        for rec in self:
            parts = ["CT"]
            if rec.class_id:
                parts.append(rec.class_id.display_name or rec.class_id.name)
            if rec.subject_id:
                parts.append(rec.subject_id.display_name or rec.subject_id.name)
            if rec.date:
                parts.append(fields.Date.to_string(rec.date))
            if rec.academic_year_id:
                parts.append(rec.academic_year_id.display_name or rec.academic_year_id.name)
            rec.name = " | ".join(parts)

    # NEW: workflow state
    state = fields.Selection(
        [("draft", "Draft"), ("done", "Done"), ("cancel", "Cancelled")],
        string="Status",
        default="draft",
        tracking=True,
    )

    line_ids = fields.One2many(
        "ct.exam.line", "exam_id", string="Exam Lines", help="Per-student marks for this exam"
    )

    def action_open_student_wizard(self):
        self.ensure_one()

        # Check if a class is selected
        if not self.class_id:
            raise UserError(_("Please select a Class first."))

        # Check if the state is 'draft'
        if self.state != "draft":
            raise UserError(_("You can only modify students while in Draft."))

        # Get the selected subject
        selected_subject = self.subject_id

        # Debugging: Print the selected class and subject to confirm
        print(f"Selected Class ID: {self.class_id.id}")
        print(f"Selected Subject: {selected_subject.name}")

        # Search for students who belong to the selected class and have the selected subject in their profile
        student_ids = self.env["op.student"].search([
            ("class_id", "=", self.class_id.id),  # Filter by class_id
            ("subjects", "in", selected_subject.id)  # Filter by subject_id in the subjects Many2many field
        ])

        # Debugging the filtered student IDs
        print(f"Filtered Students: {[student.name for student in student_ids]}")

        # If no students match, raise an error
        if not student_ids:
            raise UserError(_("No students found in this class with the selected subject."))

        # Open the wizard and pass the filtered student IDs to the context
        return {
            "type": "ir.actions.act_window",
            "name": _("Select Students"),
            "res_model": "ems.ct.exam.select.students.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_exam_id": self.id,
                "default_student_ids": student_ids.ids,  # Pass the filtered student IDs
            },
        }

    def action_set_draft(self):
        self.write({"state": "draft"})

    def action_done(self):
        self.write({"state": "done"})

    def action_cancel(self):
        self.write({"state": "cancel"})

    import_file = fields.Binary(string="Import File", attachment=True)
    import_filename = fields.Char(string="Filename")
    export_file = fields.Binary(string="Export File", readonly=True, attachment=True)
    export_filename = fields.Char(string="Export Filename", readonly=True)
    template_file = fields.Binary(string="Template", attachment=True)
    template_filename = fields.Char()

    line_count = fields.Integer(
        string="Line Count",
        compute="_compute_line_count",
        readonly=True
    )

    @api.depends('line_ids')
    def _compute_line_count(self):
        for rec in self:
            rec.line_count = len(rec.line_ids)

    def _build_structured_name(self, vals):
        """CT/<AY>/<Class>/<Subject>/<YYYYMMDD>/<SEQ>"""
        # fetch relational names safely from vals
        ay = self.env["academic.year"].browse(vals.get("academic_year_id")) if vals.get("academic_year_id") else False
        cl = self.env["op.class"].browse(vals.get("class_id")) if vals.get("class_id") else False
        sb = self.env["op.subject"].browse(vals.get("subject_id")) if vals.get("subject_id") else False
        d = vals.get("date")

        # short helpers
        def short(txt):
            return (txt or "").replace("/", "-").replace(" ", "")[:20]

        ay_s = short(ay.name if ay else "")
        cl_s = short(getattr(cl, "code", False) or cl.name if cl else "")
        sb_s = short(getattr(sb, "code", False) or sb.name if sb else "")
        d_s = d and fields.Date.to_date(d).strftime("%Y%m%d") or ""
        seq = self.env["ir.sequence"].next_by_code("ems.ct.exam.seq") or "0001"
        return "CT/{}/{}/{}/{}/{}".format(ay_s, cl_s, sb_s, d_s, seq)

    @api.model
    def create(self, vals):
        if not vals.get("name") or vals.get("name") == "New":
            # only generate if all needed fields are available
            needed = ("academic_year_id", "class_id", "subject_id", "date")
            if all(vals.get(k) for k in needed):
                vals["name"] = self._build_structured_name(vals)
            else:
                # fall back to plain sequence to keep it unique
                vals["name"] = self.env["ir.sequence"].next_by_code("ems.ct.exam.seq") or "New"
        return super().create(vals)

    def write(self, vals):
        # If key fields changed and still "New", regenerate
        key_changed = any(k in vals for k in ("academic_year_id", "class_id", "subject_id", "date"))
        for rec in self:
            if key_changed and (vals.get("name") in (False, "New") or rec.name == "New"):
                new_vals = {
                    "academic_year_id": vals.get("academic_year_id", rec.academic_year_id.id),
                    "class_id": vals.get("class_id", rec.class_id.id),
                    "subject_id": vals.get("subject_id", rec.subject_id.id),
                    "date": vals.get("date", rec.date),
                }
                vals["name"] = rec._build_structured_name(new_vals)
        return super().write(vals)

    def _template_rows(self):
        """Return list of dicts: pid, name, mark='' for all students in the class."""
        self.ensure_one()
        if not self.class_id:
            raise UserError(_("Please select a Class first."))
        students = self.env["op.student"].search([("class_id", "=", self.class_id.id)], order="name asc")
        rows = []
        for st in students:
            rows.append({
                "pid": st.pid or "",
                "name": st.display_name or st.name or "",
                "mark": "",  # left blank for user to fill
            })
        return rows


    def action_download_template_xlsx(self):
        """Download template with ONLY current line_ids students (PID, Name, Mark)."""
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_("There are no lines to export."))

        # Prepare rows from existing lines (only those visible in this exam)
        rows = []
        for ln in self.line_ids.sorted(key=lambda l: (l.student_id.display_name or "")):
            pid = (ln.student_id.pid or "")
            name = (ln.student_id.display_name or "")
            # keep existing mark if you want; or use "" to make it blank
            mark = ln.mark if ln.mark not in (False, None) else ""
            rows.append((pid, name, mark))

        # Build XLSX
        try:
            import xlsxwriter
        except Exception:
            raise UserError(_("XLSX export requires python package 'XlsxWriter'."))

        output = BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('CT Import Template')

        hdr_fmt = wb.add_format({'bold': True})
        ws.write(0, 0, "student id", hdr_fmt)
        ws.write(0, 1, "student name", hdr_fmt)
        ws.write(0, 2, "mark", hdr_fmt)

        for r, (pid, name, mark) in enumerate(rows, start=1):
            ws.write(r, 0, pid)
            ws.write(r, 1, name)
            # write number if float; otherwise write blank
            if mark == "" or mark is None:
                ws.write(r, 2, "")
            else:
                try:
                    ws.write_number(r, 2, float(mark))
                except Exception:
                    ws.write(r, 2, mark)

        ws.set_column(0, 0, 18)
        ws.set_column(1, 1, 28)
        ws.set_column(2, 2, 10)

        wb.close()
        data = output.getvalue()
        output.close()

        filename = "ct_lines_template_%s.xlsx" % (self.id,)
        self.write({
            "export_file": base64.b64encode(data),
            "export_filename": filename
        })

        return {
            "type": "ir.actions.act_url",
            "url": "/web/content?model=%s&id=%s&field=export_file&filename=%s&download=true"
                   % (self._name, self.id, filename),
            "target": "self",
        }


    def action_download_template_csv(self):
        """Generate CSV with columns: student id, student name, mark."""
        self.ensure_one()
        import csv
        from io import StringIO
        rows = self._template_rows()
        buf = StringIO()
        w = csv.writer(buf)
        w.writerow(["student id", "student name", "mark"])
        for r in rows:
            w.writerow([r["pid"], r["name"], r["mark"]])
        data = buf.getvalue().encode("utf-8-sig")
        buf.close()
        filename = "ct_lines_template_{}.csv".format(self.name or self.id)
        self.write({"template_file": base64.b64encode(data), "template_filename": filename})
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content?model=%s&id=%s&field=template_file&filename=%s&download=true"
                   % (self._name, self.id, filename),
            "target": "self",
        }

    def _resolve_student_by_pid(self, pid_token):
        pid = (str(pid_token) if pid_token is not None else "").strip()
        if not pid:
            raise UserError(_("Empty Student ID (PID) in file."))
        rec = self.env["op.student"].search([("pid", "=", pid)], limit=1)
        if not rec:
            raise UserError(_("No student found with PID '%s'.") % pid)
        return rec

    def _parse_csv_rows(self, data_bytes):
        """Expect 3 columns: student id (PID), student name, mark (header optional)."""
        text = data_bytes.decode("utf-8-sig", errors="ignore")
        rdr = csv.reader(StringIO(text))
        rows = []
        header_checked = False
        for r in rdr:
            if not r or all((not str(x).strip()) for x in r):
                continue
            if not header_checked:
                hdr = [str(x).strip().lower() for x in r]
                if "student id" in ",".join(hdr):  # treat first row as header
                    header_checked = True
                    continue
                header_checked = True
            if len(r) < 3:
                raise UserError(_("Each row must have 3 columns: student id, student name, mark. Row: %s") % r)
            pid = r[0]
            mark_token = r[2]
            st = self._resolve_student_by_pid(pid)
            try:
                mark = float(mark_token)
            except Exception:
                raise UserError(_("Invalid mark '%s' for PID '%s'.") % (mark_token, pid))
            rows.append((st.id, round(mark, 2)))
        return rows


    def _parse_xlsx_rows(self, data_bytes):
        """Expect 3 columns: student id (PID), student name, mark. First sheet."""
        if not openpyxl:
            raise UserError(_("XLSX import requires 'openpyxl' (pip install openpyxl)."))
        wb = openpyxl.load_workbook(filename=BytesIO(data_bytes), data_only=True)
        ws = wb.active
        rows = []
        header_checked = False
        for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
            vals = [("" if v is None else str(v)) for v in row]
            if not any(v.strip() for v in vals):
                continue
            if not header_checked:
                hdr_join = ",".join(v.lower().strip() for v in vals)
                if "student id" in hdr_join:
                    header_checked = True
                    continue
                header_checked = True
            if len(vals) < 3:
                raise UserError(_("Row %s must have 3 columns: student id, student name, mark.") % i)
            pid = vals[0]
            mark_raw = vals[2]
            st = self._resolve_student_by_pid(pid)
            try:
                mark = float(mark_raw)
            except Exception:
                raise UserError(_("Invalid mark '%s' at row %s.") % (mark_raw, i))
            rows.append((st.id, round(mark, 2)))
        return rows

    def _parse_import_rows(self, data_bytes, filename):
        fn = (filename or "").lower()
        if fn.endswith(".xlsx"):
            return self._parse_xlsx_rows(data_bytes)
        if fn.endswith(".csv"):
            return self._parse_csv_rows(data_bytes)
        # try CSV first, then XLSX
        try:
            return self._parse_csv_rows(data_bytes)
        except Exception:
            return self._parse_xlsx_rows(data_bytes)

        # Add this helper once in CtExam

    def _normalize_pid(self, pid):
        """Normalize PID to increase match rate across files."""
        s = (str(pid or '')).strip()
        # Excel may turn 123 -> '123.0'
        if s.endswith('.0'):
            try:
                f = float(s)
                if f.is_integer():
                    s = str(int(f))
            except Exception:
                pass
        return s.lower()


    def action_import_lines(self):
        """Import marks into existing line_ids using PID from CSV/XLSX (current exam only)."""
        import base64
        self.ensure_one()

        if self.state != "draft":
            raise UserError(_("You can only import when the exam is in Draft."))

        if not self.import_file or not self.import_filename:
            raise UserError(_("Please choose a file to import."))

        data = base64.b64decode(self.import_file or b"")
        fname = (self.import_filename or "").lower().strip()

        # ---- Parse uploaded file -> rows = [(pid, mark), ...] ----
        if fname.endswith(".csv"):
            rows = self._parse_csv_for_exam_lines(data)
        elif fname.endswith(".xlsx"):
            rows = self._parse_xlsx_for_exam_lines(data)
        else:
            # Try CSV first; if it fails user gets a clear message
            try:
                rows = self._parse_csv_for_exam_lines(data)
            except Exception:
                raise UserError(_("Unsupported file type. Please upload CSV or XLSX."))

        if not rows:
            raise UserError(_("No rows found in the file."))

        # ---- Build index of current lines (by normalized PID, with and without leading zeros) ----
        idx = {}
        for line in self.line_ids:
            raw = (line.student_id.pid or "")
            if not raw:
                continue
            k = self._normalize_pid(raw)
            idx[k] = line
            idx[k.lstrip('0') or k] = line  # also index without leading zeros

        # ---- Prepare updates (last value wins per PID) ----
        last_value = {}
        for pid_raw, mark_val in rows:
            last_value[self._normalize_pid(pid_raw)] = mark_val

        updates = []
        updated = 0
        missing = []

        for k_norm, val in last_value.items():
            # accept both normalized with/without leading zeros
            target = idx.get(k_norm) or idx.get(k_norm.lstrip('0') or k_norm)
            if not target:
                missing.append(k_norm)
                continue
            try:
                m = round(float(val), 2)
            except Exception:
                missing.append(k_norm)
                continue
            updates.append((1, target.id, {'mark': m}))
            updated += 1

        if not updates:
            # Nothing matched—tell the user a few sample PIDs so they can fix the file.
            raise UserError(_(
                "No lines were updated. The PIDs in your file did not match any current lines.\n"
                "Examples from your file (normalized): %s"
            ) % ", ".join(list(last_value.keys())[:10]))

        # ---- Write in batch to ensure it persists ----
        self.sudo().write({'line_ids': updates})
        self.flush()  # make sure DB is updated before UI reload

        # ---- Feedback & UI reload ----
        msg = _("Updated %(u)d line(s). Not matched: %(m)d.") % {'u': updated, 'm': len(missing)}
        if missing:
            msg += _("<br/><b>First missing PIDs</b>: %s") % ", ".join(missing[:20])
        self.message_post(body=msg)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Import complete'),
                'message': _('Updated %d line(s). %d PID not matched.') % (updated, len(missing)),
                'sticky': False,
                'next': {'type': 'ir.actions.client', 'tag': 'reload'},
            }
        }

# mark import
    def _apply_imported_marks(self, pid_to_mark):
        """
        pid_to_mark: dict { 'PID': mark, ... }
        Updates only existing lines whose student PID matches.
        Returns (updated_count, missing_pid_list)
        """
        self.ensure_one()
        # Build index: pid -> line
        index_by_pid = {}
        for line in self.line_ids:
            pid = (line.student_id.pid or "").strip()
            if pid:
                index_by_pid[pid] = line

        updated = 0
        missing = []
        for pid, mark in pid_to_mark.items():
            line = index_by_pid.get(str(pid).strip())
            if line:
                # write mark
                line.mark = float(mark)
                updated += 1
            else:
                missing.append(str(pid).strip())
        return updated, missing


    def _parse_csv_for_exam_lines(self, data_bytes):
        """
        Return list of (pid, mark) from CSV.
        Expect columns: student id (PID), student name, mark (header can be present).
        """
        import csv
        from io import StringIO

        text = data_bytes.decode("utf-8-sig", errors="ignore")
        rdr = csv.reader(StringIO(text))
        rows = []
        header_checked = False
        for r in rdr:
            if not r or all(not str(x).strip() for x in r):
                continue

            # Header detection (first non-empty row)
            if not header_checked:
                header_checked = True
                hdr = [str(x).strip().lower() for x in r]
                if "student id" in ",".join(hdr) or "student" in ",".join(hdr):
                    # header row, skip
                    continue
                # else treat this row as data

            if len(r) < 3:
                raise UserError(_("Each row must have 3 columns: student id, student name, mark. Row: %s") % r)

            pid = str(r[0]).strip()
            if not pid:
                raise UserError(_("Empty Student ID (PID) in row: %s") % r)

            mark_token = str(r[2]).strip()
            try:
                mark = float(mark_token)
            except Exception:
                raise UserError(_("Invalid mark '%s' for PID '%s'.") % (mark_token, pid))

            rows.append((pid, round(mark, 2)))
        return rows

    def _parse_xlsx_for_exam_lines(self, data_bytes):
        """
        Return list of (pid, mark) from XLSX.
        Expect columns: student id (PID), student name, mark (header can be present).
        """
        from io import BytesIO
        try:
            import openpyxl
        except Exception:
            raise UserError(_("XLSX import requires 'openpyxl' (pip install openpyxl)."))

        wb = openpyxl.load_workbook(BytesIO(data_bytes), data_only=True)
        ws = wb.active
        rows = []
        header_checked = False
        for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
            vals = [("" if v is None else str(v)) for v in row]
            if not any(v.strip() for v in vals):
                continue

            if not header_checked:
                header_checked = True
                hdr = ",".join(v.lower().strip() for v in vals)
                if "student id" in hdr or "student" in hdr:
                    # header line, skip
                    continue
                # else treat as data

            if len(vals) < 3:
                raise UserError(_("Row %s must have 3 columns: student id, student name, mark.") % i)

            pid = vals[0].strip()
            if not pid:
                raise UserError(_("Empty Student ID (PID) at row %s.") % i)

            mark_raw = vals[2].strip()
            try:
                mark = float(mark_raw)
            except Exception:
                raise UserError(_("Invalid mark '%s' at row %s.") % (mark_raw, i))

            rows.append((pid, round(mark, 2)))
        return rows



class CtExamLine(models.Model):
    _name = "ct.exam.line"
    _description = "CT Exam Line"
    _order = "id asc"

    exam_id = fields.Many2one("ems.ct.exam", string="Exam", required=True, ondelete="cascade")
    student_id = fields.Many2one("op.student", string="Student", required=True, index=True)
    mark = fields.Float(string="Mark", required=True, help="Mark out of 100")
    remarks = fields.Text(string="Remarks")
    student_pid = fields.Char(related="student_id.pid", store=True, readonly=True)

    @api.constrains("mark")
    def _check_mark_range(self):
        for rec in self:
            if rec.mark < 0 or rec.mark > 100:
                raise ValidationError(_("Mark must be between 0 and 100."))
