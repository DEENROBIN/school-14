# models/exam_result_generate_marks_wizard.py
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import base64
from io import BytesIO, StringIO

class ExamResultGenerateMarksWizard(models.TransientModel):
    _name = "exam.result.generate.marks.wizard"
    _description = "Generate Marks for Exam Results"

    result_ids = fields.Many2many("exam.result", string="Selected Results", readonly=True)
    s_exam_ids = fields.Many2many("exam.exam", string="Exams", required=True)

    subject_id = fields.Many2one(
        "op.subject", string="Subject", domain="[('id','in', available_subject_ids)]"
    )
    available_subject_ids = fields.Many2many(
        "op.subject", compute="_compute_available_subjects", readonly=True, store=False
    )

    method = fields.Selection(
        [("best", "Best"), ("average", "Average")],
        string="Method", default="best", required=True,
    )

    # download buffer
    export_file = fields.Binary(readonly=True)
    export_filename = fields.Char(readonly=True)

    # upload buffer
    import_file = fields.Binary(string="Import File (.xlsx / .csv)")
    import_filename = fields.Char()

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self.env.context.get("active_model") == "exam.result":
            results = self.env["exam.result"].browse(self.env.context.get("active_ids", []))
            res["result_ids"] = [(6, 0, results.ids)]
            res["s_exam_ids"] = [(6, 0, list({r.s_exam_ids.id for r in results if r.s_exam_ids}))]
        return res

    @api.depends("s_exam_ids")
    def _compute_available_subjects(self):
        for wiz in self:
            subjects = self.env["op.subject"].browse()
            for exam in wiz.s_exam_ids:
                for sched in exam.exam_schedule_ids:
                    tt = sched.timetable_id
                    if not tt:
                        continue
                    lines = tt.exam_timetable_line_ids or tt.timetable_ids
                    subjects |= lines.mapped("subject_id")
            wiz.available_subject_ids = subjects

    @api.onchange("s_exam_ids")
    def _onchange_s_exam_ids(self):
        if self.subject_id and self.subject_id.id not in self.available_subject_ids.ids:
            self.subject_id = False

    def _get_results_scope(self):
        """All exam.result rows in scope (chosen exams, optionally narrowed by preselected result_ids)."""
        Result = self.env["exam.result"]
        if self.result_ids:
            return self.result_ids.filtered(lambda r: r.s_exam_ids and r.s_exam_ids.id in self.s_exam_ids.ids)
        return Result.search([("s_exam_ids", "in", self.s_exam_ids.ids)])

    # ------------------------
    # TEMPLATE (download)
    # ------------------------
    def action_download_template_xlsx(self):
        self.ensure_one()
        if not self.s_exam_ids:
            raise UserError(_("Please select at least one Exam."))
        if not self.subject_id:
            raise UserError(_("Please select a Subject first."))

        results = self._get_results_scope()
        if not results:
            raise UserError(_("No exam results found for the selected exam(s)."))

        students = results.mapped("student_id")
        if not students:
            raise UserError(_("No students found on exam results."))

        try:
            import xlsxwriter
        except Exception:
            raise UserError(_("XLSX export requires python package 'XlsxWriter'."))

        out = BytesIO()
        wb = xlsxwriter.Workbook(out, {"in_memory": True})
        ws = wb.add_worksheet("Marks Template")

        hdr = wb.add_format({"bold": True})
        # NOTE: use 'terms' (plural) to match your model
        headers = ["student_id", "student_name", "subject", "sba_marks", "terms"]
        for c, h in enumerate(headers):
            ws.write(0, c, h, hdr)

        subject_label = self.subject_id.display_name or self.subject_id.name or ""
        row = 1
        for st in students.sorted(lambda s: (s.display_name or s.name or "").lower()):
            ws.write(row, 0, st.pid or "")
            ws.write(row, 1, st.display_name or st.name or "")
            ws.write(row, 2, subject_label)
            ws.write(row, 3, "")  # sba_marks
            ws.write(row, 4, "")  # terms
            row += 1

        ws.set_column(0, 0, 16)
        ws.set_column(1, 1, 32)
        ws.set_column(2, 2, 28)
        ws.set_column(3, 3, 12)
        ws.set_column(4, 4, 12)

        wb.close()
        data = out.getvalue()
        out.close()

        filename = "exam_marks_template_%s.xlsx" % fields.Date.today()
        self.write({"export_file": base64.b64encode(data), "export_filename": filename})
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content?model=%s&id=%s&field=export_file&filename=%s&download=true"
                   % (self._name, self.id, filename),
            "target": "self",
        }

    # ------------------------
    # IMPORT (upload)
    # ------------------------
    def action_import_template(self):
        self.ensure_one()
        if not self.s_exam_ids:
            raise UserError(_("Please select at least one Exam."))
        if not self.subject_id:
            raise UserError(_("Please select a Subject."))
        if not self.import_file:
            raise UserError(_("Please choose a .xlsx or .csv file to import."))

        data = base64.b64decode(self.import_file or b"")
        fname = (self.import_filename or "").lower()

        def _looks_xlsx(b):  # xlsx is a zip => starts with PK
            return b[:2] == b"PK"

        # ---- Parse rows
        if fname.endswith(".csv"):
            rows = self._parse_csv_rows(data)
        elif fname.endswith(".xlsx") or _looks_xlsx(data):
            rows = self._parse_xlsx_rows(data)
        else:
            try:
                rows = self._parse_csv_rows(data)
            except Exception:
                rows = self._parse_xlsx_rows(data)

        if not rows:
            raise UserError(_("No rows found in the file."))

        # ---- Validate subject (optional but if present must match)
        # rows may include "subject" key per row; collect distinct non-empty labels
        file_subjects = {(r.get("subject") or "").strip() for r in rows}
        file_subjects.discard("")  # remove empties
        if len(file_subjects) > 1:
            raise UserError(_(
                "The file contains multiple different Subject values: %s.\n"
                "Please upload a template for a single subject."
            ) % ", ".join(sorted(list(file_subjects))[:5]))
        if file_subjects:
            label = list(file_subjects)[0]
            expected = (self.subject_id.display_name or self.subject_id.name or "").strip()
            if label.lower() != expected.lower():
                raise UserError(_(
                    "Subject in the file (%s) does not match the selected Subject (%s). "
                    "Please upload the correct template."
                ) % (label, expected))

        # ---- Build PID->values (last wins, track duplicates)
        pid_to_vals, duplicates = {}, set()
        for r in rows:
            pid = (r.get("pid") or "").strip()
            if not pid:
                continue
            if pid in pid_to_vals:
                duplicates.add(pid)
            pid_to_vals[pid] = {"sba": r.get("sba"), "terms": r.get("terms")}

        # ---- Scope results + PID checks
        results = self._get_results_scope()
        if not results:
            raise UserError(_("No exam results found for the selected exam(s)."))

        allowed_pids = {(res.student_id.pid or "").strip() for res in results if res.student_id}
        allowed_pids.discard("")
        file_pids = set(pid_to_vals.keys())

        unknown_pids = sorted(list(file_pids - allowed_pids))[:10]
        missing_pids = sorted(list(allowed_pids - file_pids))[:10]

        if unknown_pids:
            raise UserError(_(
                "Some Student IDs in the file do not belong to the selected exam result(s):\n%s%s"
            ) % (", ".join(unknown_pids),
                 _("\n… and more") if len(file_pids - allowed_pids) > 10 else ""))

        # Missing PIDs aren’t fatal, but we’ll report at the end.

        # ---- Apply: exam.subject lines (exam_id, subject_id, sba_marks, terms)
        Line = self.env["exam.subject"]
        fk = "exam_id"
        terms_field = "terms"  # your model uses 'terms'

        updated, skipped = 0, 0
        for res in results:
            pid = (res.student_id.pid or "").strip()
            vals = pid_to_vals.get(pid)
            if not vals:
                skipped += 1
                continue

            sba = vals["sba"]
            terms = vals["terms"]

            # find/create the line for this subject
            domain = [(fk, "=", res.id), ("subject_id", "=", self.subject_id.id)]
            line = Line.search(domain, limit=1)

            to_write = {}
            if sba is not None:
                to_write["sba_marks"] = sba
            if terms is not None:
                to_write[terms_field] = terms

            if not to_write:
                continue  # nothing to write for this student

            if line:
                line.write(to_write)
            else:
                cv = {fk: res.id, "subject_id": self.subject_id.id}
                cv.update(to_write)
                Line.create(cv)
            updated += 1

        # ---- Success toast + close wizard
        # ---- Success toast + close wizard (Odoo 14 way)
        msg_lines = [_("Marks updated for %d student(s).") % updated]
        if duplicates:
            msg_lines.append(_("Note: duplicate rows for %d PID(s); last value used.") % len(duplicates))
        if missing_pids:
            msg_lines.append(
                _("Rows for %d student(s) were missing in the file (first few): %s") %
                (len(allowed_pids - file_pids), ", ".join(missing_pids))
            )

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Success"),
                "message": "\n".join(msg_lines),
                "type": "success",
                "sticky": False,
                # After showing the toast, close the wizard:
                "next": {"type": "ir.actions.act_window_close"},
            },
        }

    # -------- parsers --------
    def _parse_csv_rows(self, data_bytes):
        """
        Accept headers (case-insensitive):
          student_id, student_name, subject, sba_marks, terms
        Also accepts legacy 'term' for terms.
        Returns list of dicts: {"pid": str, "sba": float|None, "terms": float|None, "subject": str}
        """
        import csv
        text = data_bytes.decode("utf-8-sig", errors="ignore")
        rdr = csv.reader(StringIO(text))
        rows, header = [], None
        for raw in rdr:
            if not raw or all(not (str(x).strip()) for x in raw):
                continue
            if header is None:
                header = [str(x).strip().lower() for x in raw]
                continue
            rec = dict(zip(header, raw))
            pid = (rec.get("student_id") or "").strip()
            sba_raw = (rec.get("sba_marks") or "").strip()
            terms_raw = (rec.get("terms") or rec.get("term") or "").strip()
            subject = (rec.get("subject") or "").strip()

            sba = None
            if sba_raw != "":
                try:
                    sba = float(sba_raw)
                except Exception:
                    raise UserError(_("Invalid SBA value '%s' for PID '%s'.") % (sba_raw, pid))

            terms = None
            if terms_raw != "":
                try:
                    terms = float(terms_raw)
                except Exception:
                    raise UserError(_("Invalid Terms value '%s' for PID '%s'.") % (terms_raw, pid))

            rows.append({"pid": pid, "sba": sba, "terms": terms, "subject": subject})
        return rows

    def _parse_xlsx_rows(self, data_bytes):
        """Same headers as CSV; reads first sheet."""
        try:
            import openpyxl
        except Exception:
            raise UserError(_("XLSX import requires python package 'openpyxl'."))

        wb = openpyxl.load_workbook(BytesIO(data_bytes), data_only=True)
        ws = wb.active
        rows, header = [], None
        for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
            vals = [("" if v is None else str(v)) for v in row]
            if not any(v.strip() for v in vals):
                continue
            if header is None:
                header = [v.strip().lower() for v in vals]
                continue
            rec = dict(zip(header, vals))
            pid = (rec.get("student_id") or "").strip()
            sba_raw = (rec.get("sba_marks") or "").strip()
            terms_raw = (rec.get("terms") or rec.get("term") or "").strip()
            subject = (rec.get("subject") or "").strip()

            sba = None
            if sba_raw != "":
                try:
                    sba = float(sba_raw)
                except Exception:
                    raise UserError(_("Invalid SBA value '%s' at row %s.") % (sba_raw, i))

            terms = None
            if terms_raw != "":
                try:
                    terms = float(terms_raw)
                except Exception:
                    raise UserError(_("Invalid Terms value '%s' at row %s.") % (terms_raw, i))

            rows.append({"pid": pid, "sba": sba, "terms": terms, "subject": subject})
        return rows

    mode = fields.Selection(
        [('download', 'Download Template'), ('upload', 'Upload Filled Template')],
        default='download',
        required=True,
    )

    @api.onchange('mode')
    def _onchange_mode_clear_file(self):
        if self.mode == 'download':
            self.import_file = False
            self.import_filename = False
