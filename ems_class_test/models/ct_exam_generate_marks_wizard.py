# models/ct_exam_generate_marks_wizard.py

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from collections import defaultdict
from odoo.tools.safe_eval import safe_eval
import base64, csv
from io import StringIO, BytesIO

try:
    import openpyxl  # for .xlsx import
except Exception:
    openpyxl = None



class CtExamGenerateMarksWizard(models.TransientModel):
    _name = "ems.ct.exam.generate.marks.wizard"
    _description = "Generate CT Marks Entry Records"

    name = fields.Char(readonly=True, compute="_compute_name")

    @api.depends("academic_year_id", "class_id", "subject_id", "start_date", "end_date", "use_best_mark",
                 "use_avg_mark")
    def _compute_name(self):
        for w in self:
            meth = "Best" if w.use_best_mark else ("Average" if w.use_avg_mark else "")
            ay = w.academic_year_id.display_name or ""
            cls = w.class_id.display_name or ""
            sub = w.subject_id.display_name or ""
            dates = ""
            if w.start_date and w.end_date:
                dates = "%s–%s" % (w.start_date, w.end_date)
            parts = [p for p in ["CT", ay, cls, sub, dates, meth] if p]
            w.name = " | ".join(parts)

    start_date = fields.Date(string="Start Date", required=True)
    end_date = fields.Date(string="End Date", required=True)
    academic_year_id = fields.Many2one("academic.year", string="Academic Year", required=True)
    class_id = fields.Many2one("op.class", string="Class", required=True)
    subject_id = fields.Many2one("op.subject", string="Subject", required=True)
    use_best_mark = fields.Boolean(string="Use Best Mark")
    use_avg_mark = fields.Boolean(string="Use Average Mark")

    # NEW: preview lines (transient)
    preview_line_ids = fields.One2many(
        "ems.ct.exam.generate.marks.wizard.line",
        "wizard_id",
        string="Preview Lines"
    )

    @api.constrains("start_date", "end_date")
    def _check_dates(self):
        for w in self:
            if w.start_date and w.end_date and w.start_date > w.end_date:
                raise ValidationError(_("End Date must be on or after Start Date."))

    @api.onchange("use_best_mark")
    def _onchange_use_best(self):
        """Make the two booleans mutually exclusive (radio-like)."""
        if self.use_best_mark:
            self.use_avg_mark = False

    @api.onchange("use_avg_mark")
    def _onchange_use_avg(self):
        if self.use_avg_mark:
            self.use_best_mark = False

    def _get_method(self):
        """Return ('best'|'average', display_text). Error if none/both selected."""
        self.ensure_one()
        if self.use_best_mark and self.use_avg_mark:
            raise UserError(_("Select either Best Mark or Average Mark, not both."))
        if not self.use_best_mark and not self.use_avg_mark:
            raise UserError(_("Please select Best Mark or Average Mark."))
        return ("best", _("Best")) if self.use_best_mark else ("average", _("Average"))

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_ids = self.env.context.get("active_ids") or []
        if len(active_ids) == 1 and self.env.context.get("active_model") == "ems.ct.exam":
            exam = self.env["ems.ct.exam"].browse(active_ids[0])
            res.setdefault("start_date", exam.date)
            res.setdefault("end_date", exam.date)
            res.setdefault("academic_year_id", exam.academic_year_id.id or False)
            res.setdefault("class_id", exam.class_id.id or False)
            res.setdefault("subject_id", exam.subject_id.id or False)
        return res

    def action_generate(self):
        self.ensure_one()
        method, _method_txt = self._get_method()

        # 1) gather ct lines
        lines = self.env["ct.exam.line"].search([
            ("exam_id.date", ">=", self.start_date),
            ("exam_id.date", "<=", self.end_date),
            ("exam_id.academic_year_id", "=", self.academic_year_id.id),
            ("exam_id.class_id", "=", self.class_id.id),
            ("exam_id.subject_id", "=", self.subject_id.id),
            ("exam_id.state", "!=", "cancel"),
        ])
        if not lines:
            raise UserError(_("No marks found for the given filters."))

        # 2) aggregate by student
        marks_by_student = defaultdict(list)
        for ln in lines:
            if ln.student_id and ln.mark not in (False, None):
                marks_by_student[ln.student_id.id].append(float(ln.mark))
        if not marks_by_student:
            raise UserError(_("No valid marks to aggregate."))

        results = []
        for sid, arr in marks_by_student.items():
            if not arr:
                continue
            val = max(arr) if method == "best" else (sum(arr) / len(arr))
            results.append((sid, round(val, 2)))
        if not results:
            raise UserError(_("No computed results for the given filters."))

        MarkEntry = self.env["ems.ct.mark.entry"]

        # 3) (optional) keep or remove old rows. If you want to keep history, comment out this block.
        old = MarkEntry.search([
            ("start_date", "=", self.start_date),
            ("end_date", "=", self.end_date),
            ("academic_year_id", "=", self.academic_year_id.id),
            ("class_id", "=", self.class_id.id),
            ("subject_id", "=", self.subject_id.id),
            ("method", "=", method),
        ])
        if old:
            old.unlink()

        # 4) create a Run
        Run = self.env["ems.ct.mark.run"]
        run = Run.create({
            "start_date": self.start_date,
            "end_date": self.end_date,
            "academic_year_id": self.academic_year_id.id,
            "class_id": self.class_id.id,
            "subject_id": self.subject_id.id,
            "method": method,
        })

        # 5) create entries linked to the run
        MarkEntry.create([{
            "run_id": run.id,  # link to the run
            "start_date": self.start_date,
            "end_date": self.end_date,
            "academic_year_id": self.academic_year_id.id,
            "class_id": self.class_id.id,
            "subject_id": self.subject_id.id,
            "student_id": sid,
            "method": method,
            "mark": val,
        } for sid, val in results])

        # 6) open the Run
        return {
            "type": "ir.actions.act_window",
            "res_model": "ems.ct.mark.run",
            "res_id": run.id,
            "view_mode": "form",
            "target": "current",
        }


    # def action_generate(self):
    #     self.ensure_one()
    #     method, _method_txt = self._get_method()
    #
    #     lines = self.env["ct.exam.line"].search([
    #         ("exam_id.date", ">=", self.start_date),
    #         ("exam_id.date", "<=", self.end_date),
    #         ("exam_id.academic_year_id", "=", self.academic_year_id.id),
    #         ("exam_id.class_id", "=", self.class_id.id),
    #         ("exam_id.subject_id", "=", self.subject_id.id),
    #         ("exam_id.state", "!=", "cancel"),
    #     ])
    #     if not lines:
    #         raise UserError(_("No marks found for the given filters."))
    #
    #     marks_by_student = defaultdict(list)
    #     for ln in lines:
    #         if ln.student_id and ln.mark not in (False, None):
    #             marks_by_student[ln.student_id.id].append(float(ln.mark))
    #     if not marks_by_student:
    #         raise UserError(_("No valid marks to aggregate."))
    #
    #     results = []
    #     for sid, arr in marks_by_student.items():
    #         if not arr:
    #             continue
    #         val = max(arr) if method == "best" else (sum(arr) / len(arr))
    #         results.append((sid, round(val, 2)))
    #     if not results:
    #         raise UserError(_("No computed results for the given filters."))
    #
    #     MarkEntry = self.env["ems.ct.mark.entry"]
    #     old = MarkEntry.search([
    #         ("start_date", "=", self.start_date),
    #         ("end_date", "=", self.end_date),
    #         ("academic_year_id", "=", self.academic_year_id.id),
    #         ("class_id", "=", self.class_id.id),
    #         ("subject_id", "=", self.subject_id.id),
    #         ("method", "=", method),
    #     ])
    #     if old:
    #         old.unlink()
    #
    #     MarkEntry.create([{
    #         "start_date": self.start_date,
    #         "end_date": self.end_date,
    #         "academic_year_id": self.academic_year_id.id,
    #         "class_id": self.class_id.id,
    #         "subject_id": self.subject_id.id,
    #         "student_id": sid,
    #         "method": method,
    #         "mark": val,
    #     } for sid, val in results])
    #
    #     action = self.env.ref("ems_class_test.action_ems_ct_mark_entry").read()[0]
    #     action["domain"] = [
    #         ("start_date", "=", self.start_date),
    #         ("end_date", "=", self.end_date),
    #         ("academic_year_id", "=", self.academic_year_id.id),
    #         ("class_id", "=", self.class_id.id),
    #         ("subject_id", "=", self.subject_id.id),
    #         ("method", "=", method),
    #     ]
    #
    #     # ---- make sure context is a dict, even if it came as a string ----
    #     ctx = action.get("context")
    #     if isinstance(ctx, str):
    #         try:
    #             ctx = safe_eval(ctx) or {}
    #         except Exception:
    #             ctx = {}
    #     elif not isinstance(ctx, dict):
    #         ctx = {}
    #
    #     # Turn on your saved search/group-by filters
    #     ctx.update({
    #         'search_default_group_class': 1,
    #         'search_default_group_batch': 1,  # keep if you have a <filter name="group_batch" .../>
    #     })
    #     action["context"] = ctx
    #
    #     return action

        # --------- PREVIEW helpers & action ----------

    def _compute_from_ct_lines(self):
        self.ensure_one()
        method, _method_txt = self._get_method()
        lines = self.env["ct.exam.line"].search([
            ("exam_id.date", ">=", self.start_date),
            ("exam_id.date", "<=", self.end_date),
            ("exam_id.academic_year_id", "=", self.academic_year_id.id),
            ("exam_id.class_id", "=", self.class_id.id),
            ("exam_id.subject_id", "=", self.subject_id.id),
            ("exam_id.state", "!=", "cancel"),
        ])
        if not lines:
            return []
        marks_by_student = defaultdict(list)
        for ln in lines:
            if ln.student_id and ln.mark not in (False, None):
                marks_by_student[ln.student_id.id].append(float(ln.mark))
        results = []
        for sid, arr in marks_by_student.items():
            if not arr:
                continue
            val = max(arr) if method == "best" else (sum(arr) / len(arr))
            results.append((sid, round(val, 2)))
        return results

    def action_preview(self):
        self.ensure_one()
        _method, _method_txt = self._get_method()
        results = self._compute_from_ct_lines()
        cmds = [(5, 0, 0)]
        for sid, val in results:
            cmds.append((0, 0, {"student_id": sid, "computed_mark": val}))
        self.preview_line_ids = cmds
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
        }

    export_file = fields.Binary(readonly=True)
    export_filename = fields.Char(readonly=True)

    # ---------- helpers ----------
    def _get_preview_rows(self):
        """Return list of dicts with pid, name, mark."""
        self.ensure_one()
        rows = []
        if self.preview_line_ids:
            for l in self.preview_line_ids:
                if l.student_id:
                    rows.append({
                        "pid": l.student_id.pid or "",
                        "name": l.student_id.display_name or "",
                        "mark": l.computed_mark,
                    })
            return rows
        # fallback to compute
        computed = self._compute_from_ct_lines()
        Student = self.env["op.student"]
        for sid, value in computed:
            st = Student.browse(sid)
            rows.append({"pid": st.pid or "", "name": st.display_name or "", "mark": round(value, 2)})
        return rows

    def action_export_preview_csv(self):
        from io import StringIO
        import base64, csv
        self.ensure_one()
        rows = self._get_preview_rows()
        if not rows:
            raise UserError(_("No preview data to export."))
        buf = StringIO()
        writer = csv.writer(buf)
        # exact headers as requested
        writer.writerow(["student id", "student name", "mark"])
        for r in rows:
            writer.writerow([r["pid"], r["name"], r["mark"]])
        data = buf.getvalue().encode("utf-8-sig")
        buf.close()
        filename = "ct_preview_%s_%s_%s_%s_%s.csv" % (
            (self.start_date or ""), (self.end_date or ""),
            self.academic_year_id.id or 0, self.class_id.id or 0, self.subject_id.id or 0
        )
        self.write({"export_file": base64.b64encode(data), "export_filename": filename})
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content?model=%s&id=%s&field=export_file&filename=%s&download=true" % (
                self._name, self.id, filename),
            "target": "self",
        }

    def action_export_preview_xlsx(self):
        from io import BytesIO
        import base64
        try:
            import xlsxwriter
        except Exception:
            raise UserError(_("XLSX export requires 'XlsxWriter' (pip install XlsxWriter)."))
        self.ensure_one()
        rows = self._get_preview_rows()
        if not rows:
            raise UserError(_("No preview data to export."))
        output = BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Preview')
        headers = ["student id", "student name", "mark"]
        bold = wb.add_format({'bold': True})
        for c, h in enumerate(headers):
            ws.write(0, c, h, bold)
        for r, row in enumerate(rows, start=1):
            ws.write(r, 0, row["pid"])
            ws.write(r, 1, row["name"])
            ws.write_number(r, 2, float(row["mark"] or 0))
        ws.set_column(0, 0, 18)
        ws.set_column(1, 1, 28)
        ws.set_column(2, 2, 12)
        wb.close()
        data = output.getvalue()
        output.close()
        filename = "ct_preview_%s_%s_%s_%s_%s.xlsx" % (
            (self.start_date or ""), (self.end_date or ""),
            self.academic_year_id.id or 0, self.class_id.id or 0, self.subject_id.id or 0
        )
        self.write({"export_file": base64.b64encode(data), "export_filename": filename})
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content?model=%s&id=%s&field=export_file&filename=%s&download=true" % (
                self._name, self.id, filename),
            "target": "self",
        }

    import_file = fields.Binary(string="Import File")
    import_filename = fields.Char(string="Filename")

    # --- IMPORT helpers ---
    def _resolve_student_by_pid(self, token):
        pid = (str(token) if token is not None else "").strip()
        if not pid:
            raise UserError(_("Empty Student ID (PID) in file."))
        rec = self.env["op.student"].search([("pid", "=", pid)], limit=1)
        if not rec:
            raise UserError(_("No student found with PID '%s'.") % pid)
        return rec.id

    def _parse_csv(self, data_bytes):
        import csv
        from io import StringIO
        text = data_bytes.decode("utf-8-sig", errors="ignore")
        rdr = csv.reader(StringIO(text))
        rows = []
        header_skipped = False
        for r in rdr:
            if not r or all((not str(x).strip()) for x in r):
                continue
            # Header detection (case-insensitive)
            if not header_skipped:
                hdr = [str(x).strip().lower() for x in r]
                if "student id" in ",".join(hdr) or "student" in ",".join(hdr):
                    header_skipped = True
                    continue
            # Expect: student id (PID), student name, mark
            if len(r) < 3:
                raise UserError(_("Each row must have 3 columns: student id, student name, mark. Row: %s") % r)
            pid = r[0]
            mark_token = r[2]
            sid = self._resolve_student_by_pid(pid)
            try:
                mark = float(mark_token)
            except Exception:
                raise UserError(_("Invalid mark '%s' for PID '%s'.") % (mark_token, pid))
            rows.append((sid, round(mark, 2)))
        return rows

    def _parse_xlsx(self, data_bytes):
        from io import BytesIO
        try:
            import openpyxl
        except Exception:
            raise UserError(_("XLSX import requires 'openpyxl' (pip install openpyxl)."))
        wb = openpyxl.load_workbook(filename=BytesIO(data_bytes), data_only=True)
        ws = wb.active
        rows = []
        header_skipped = False
        for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
            vals = [("" if v is None else str(v)) for v in row]
            if not any(v.strip() for v in vals):
                continue
            if not header_skipped:
                hdr = ",".join(v.lower().strip() for v in vals)
                if "student id" in hdr or "student" in hdr:
                    header_skipped = True
                    continue
            if len(vals) < 3:
                raise UserError(_("Row %s must have 3 columns: student id, student name, mark.") % i)
            pid = vals[0]
            mark_raw = vals[2]
            sid = self._resolve_student_by_pid(pid)
            try:
                mark = float(mark_raw)
            except Exception:
                raise UserError(_("Invalid mark '%s' at row %s.") % (mark_raw, i))
            rows.append((sid, round(mark, 2)))
        return rows

    def action_import_preview(self):
        """Upload CSV/XLSX and load preview_line_ids (replacing current)."""
        self.ensure_one()
        if not self.import_file or not self.import_filename:
            raise UserError(_("Please choose a file to import."))

        data = base64.b64decode(self.import_file)
        fname = (self.import_filename or "").lower()

        if fname.endswith(".csv"):
            parsed = self._parse_csv(data)
        elif fname.endswith(".xlsx"):
            parsed = self._parse_xlsx(data)
        else:
            # try CSV by default
            try:
                parsed = self._parse_csv(data)
            except Exception:
                raise UserError(_("Unsupported file type. Please upload CSV or XLSX."))

        if not parsed:
            raise UserError(_("No rows found in the file."))

        # Replace preview with imported rows
        cmds = [(5, 0, 0)]
        # de-duplicate by last occurrence in file
        seen = {}
        for sid, mark in parsed:
            seen[sid] = mark
        for sid, mark in seen.items():
            cmds.append((0, 0, {"student_id": sid, "computed_mark": mark}))
        self.preview_line_ids = cmds

        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
        }


class CtExamGenerateMarksWizardLine(models.TransientModel):
    _name = "ems.ct.exam.generate.marks.wizard.line"
    _description = "CT Marks Preview Line"

    wizard_id = fields.Many2one(
        "ems.ct.exam.generate.marks.wizard",
        required=True,
        ondelete="cascade"
    )
    student_id = fields.Many2one("op.student", string="Student", required=True)
    computed_mark = fields.Float(string="Mark", digits=(16, 2))


class EmsCtMarkEntry(models.Model):
    _name = "ems.ct.mark.entry"
    _description = "CT Aggregated Mark Entry"
    _order = "start_date desc, end_date desc, id desc"


    run_id = fields.Many2one("ems.ct.mark.run", string="Run", index=True)  # NEW
    start_date = fields.Date(required=True)
    end_date = fields.Date(required=True)
    academic_year_id = fields.Many2one("academic.year", string="Academic Year", required=True, index=True)
    class_id = fields.Many2one("op.class", string="Class", required=True, index=True)
    subject_id = fields.Many2one("op.subject", string="Subject", required=True, index=True)
    student_id = fields.Many2one("op.student", string="Student", required=True, index=True)

    method = fields.Selection([("best", "Best"), ("average", "Average")], required=True, index=True)
    mark = fields.Float(string="Computed Mark", required=True, digits=(16, 2),group_operator=False,)
    # NEW
    batch_name = fields.Char(string="Examination", compute="_compute_batch", store=True, index=True)
    batch_key = fields.Char(string="Run Key", compute="_compute_batch", store=True, index=True)

    @api.depends("start_date", "end_date", "academic_year_id", "class_id", "subject_id", "method")
    def _compute_batch(self):
        for r in self:
            ay = r.academic_year_id.display_name or ""
            cls = r.class_id.display_name or ""
            sub = r.subject_id.display_name or ""
            r.batch_name = " | ".join([p for p in (ay, cls, sub) if p])
            r.batch_key = "%s|%s|%s|%s|%s|%s" % (
                r.start_date or "", r.end_date or "",
                r.academic_year_id.id or 0, r.class_id.id or 0,
                r.subject_id.id or 0, r.method or "",
            )
