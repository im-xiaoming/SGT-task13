from odoo import models, fields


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
