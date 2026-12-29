from odoo import models, fields


class CrmDealWizard(models.TransientModel):
    _name = "crm.deal.wizard"
    _description = "Create CRM Deal Wizard"

    deal_name = fields.Char(
        string="Deal Name",
        required=True,
    )

    partner_id = fields.Many2one(
        "res.partner",
        string="Contact",
    )

    phone = fields.Char(
        string="Phone",
    )

    email_from = fields.Char(
        string="Email",
    )

    expected_revenue = fields.Float(
        string="Expected Revenue",
    )

    user_id = fields.Many2one(
        "res.users",
        string="Salesperson",
    )

    event_name = fields.Char(
        string="Event",
    )

    event_location = fields.Char(
        string="Event Location",
    )



    def action_create_deal(self):
        self.ensure_one()

        deal = self.env["crm.lead"].create({
            "name": self.deal_name,
            "type": "opportunity",
            "partner_id": self.partner_id.id,
            "phone": self.phone,
            "email_from": self.email_from,
            "expected_revenue": self.expected_revenue,
            "user_id": self.user_id.id,
            "event_name": self.event_name,
            "event_location": self.event_location,
        })

        self.env["crm.google.sheet.sync.job"].create({
            "lead_id": deal.id,
        })

        return {
            "type": "ir.actions.act_window",
            "res_model": "crm.lead",
            "res_id": deal.id,
            "view_mode": "form",
            "target": "current",
        }