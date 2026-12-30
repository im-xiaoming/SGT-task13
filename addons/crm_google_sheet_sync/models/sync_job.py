from odoo import models, fields, api
from ..services.google_sheet_service import GoogleSheetService
from datetime import timedelta


class SyncJob(models.Model):
    _name = "crm.google.sheet.sync.job"
    _description = "Google Sheet Sync Job"

    lead_id = fields.Many2one(
        "crm.lead",
        string="Deal",
        required=True,
        ondelete="cascade",
    )

    state = fields.Selection(
        [
            ("pending", "Pending"),
            ("processing", "Processing"),
            ("success", "Success"),
            ("failed", "Failed"),
        ],
        string="Status",
        default="pending",
        required=True,
    )

    attempt_count = fields.Integer(
        string="Attempt Count",
        default=0,
    )

    error_message = fields.Text(
        string="Error Message",
    )

    max_attempts = fields.Integer(
        string="Maximum Attempts",
        default=5,
    )

    last_attempt_at = fields.Datetime(
        string="Last Attempt At",
    )

    next_retry_at = fields.Datetime(
        string="Next Retry At",
    )

    google_sheet_row = fields.Integer(
        string="Google Sheet Row",
    )

    idempotency_key = fields.Char(
        string="Idempotency Key",
        copy=False,
    )

    def _send_deal_to_sheet(self, worksheet):
        self.ensure_one()
        row = self.lead_id._prepare_google_sheet_row()
        row[-1] = "success"
        GoogleSheetService().append_deal(worksheet, row)
        self.write({
            "state": "success",
            "next_retry_at": False,
            "error_message": False,
        })
        self.lead_id.google_sheet_sync_status = "success"

    @api.model
    def _process_pending_jobs(self, worksheet):
        now = fields.Datetime.now()
        jobs = self.search([
            ("state", "=", "pending"),
            "|",
            ("next_retry_at", "=", False),
            ("next_retry_at", "<=", now),
        ], limit=20)

        for job in jobs:
            job.write({
                "attempt_count": job.attempt_count + 1,
                "last_attempt_at": now,
            })
            try:
                with self.env.cr.savepoint():
                    job._send_deal_to_sheet(worksheet)
            except Exception:
                if job.attempt_count >= job.max_attempts:
                    job.write({
                        "state": "failed",
                        "next_retry_at": False,
                        "error_message": "Maximum attempts reached.",
                    })
                    job.lead_id.google_sheet_sync_status = "failed"
                else:
                    job.write({
                        "state": "pending",
                        "next_retry_at": now + timedelta(minutes=5),
                        "error_message": "Sync failed. Retry scheduled.",
                    })

    @api.model
    def _sync_with_client(self, client):
        worksheet = GoogleSheetService().get_worksheet(client)
        self._process_pending_jobs(worksheet)

    @api.model
    def _cron_process_sync_jobs(self):
        now = fields.Datetime.now()
        jobs = self.search([
            ("state", "=", "pending"),
            "|",
            ("next_retry_at", "=", False),
            ("next_retry_at", "<=", now),
        ], limit=1)
        if not jobs:
            return

        # The service must supply an authorized client before cron can run.
        client = GoogleSheetService().get_client()
        self._sync_with_client(client)
