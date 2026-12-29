from odoo import models, fields


class CrmLead(models.Model):
    _inherit = "crm.lead"

    google_sheet_sync_status = fields.Selection(
        [
            ("pending", "Pending"),
            ("success", "Success"),
            ("failed", "Failed"),
        ],
        string="Google Sheet Sync Status",
        default="pending",
        copy=False,
    )
    event_name = fields.Char(
        string="Event",
    )

    event_location = fields.Char(
        string="Event Location",
    )