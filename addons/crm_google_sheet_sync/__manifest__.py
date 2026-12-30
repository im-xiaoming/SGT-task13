
{
    "name": "CRM Google Sheet Sync",
    "version": "19.0.1.0.0",
    "category": "Sales/CRM",
    "summary": "Synchronize CRM deals to Google Sheets",
    "description": """
        Automatically synchronize Odoo CRM deals
        to Google Sheets for monitoring.
    """,
    "author": "Custom Development",
    "license": "LGPL-3",

    "depends": [
        "crm",
    ],

    "data": [
        "security/ir.model.access.csv",
        "views/crm_lead_views.xml",
        "views/crm_deal_wizard_views.xml",
        "views/sync_job_views.xml",
        "data/sync_cron.xml",
    ],

    "installable": True,
    "application": True,
}
