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


    def _prepare_google_sheet_row(self):
        self.ensure_one()

        return [
            self.id,
            self.name,
            self.partner_id.name or self.contact_name or "",
            self.phone or "",
            self.email_from or "",
            self.expected_revenue,
            self.user_id.name or "",
            self.event_name or "",
            self.event_location or "",
            fields.Datetime.to_string(self.create_date) if self.create_date else "",
            self.google_sheet_sync_status or "",
        ]