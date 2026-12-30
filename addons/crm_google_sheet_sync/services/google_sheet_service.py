import os
import gspread

class GoogleSheetService:

    SPREADSHEET_ID = os.getenv("GOOGLE_SPREADSHEET_ID")
    WORKSHEET_NAME = os.getenv("GOOGLE_WORKSHEET_NAME")
    SERVICE_ACCOUNT_FILE = os.getenv(
        "GOOGLE_SERVICE_ACCOUNT_FILE",
        "/run/secrets/google-service-account.json",
    )

    HEADERS = [
        "Deal ID",
        "Deal Name",
        "Contact",
        "Phone",
        "Email",
        "Amount",
        "Salesperson",
        "Event",
        "Event Location",
        "Created Date",
        "Sync Status",
    ]

    def get_client(self):
        if not os.path.isfile(self.SERVICE_ACCOUNT_FILE):
            raise FileNotFoundError(
                "Google service account file is missing. Configure "
                "GOOGLE_SERVICE_ACCOUNT_HOST_PATH in the environment."
            )

        return gspread.service_account(filename=self.SERVICE_ACCOUNT_FILE)

    def get_worksheet(self, client):
        if not self.SPREADSHEET_ID or not self.WORKSHEET_NAME:
            raise ValueError("Google Sheet settings are missing.")

        spreadsheet = client.open_by_key(self.SPREADSHEET_ID)
        return spreadsheet.worksheet(self.WORKSHEET_NAME)

    def ensure_headers(self, worksheet):
        existing_headers = worksheet.row_values(1)

        if not existing_headers:
            if any(
                any(str(cell).strip() for cell in row)
                for row in worksheet.get_all_values()
            ):
                raise ValueError("Sheet has data but no headers.")

            worksheet.update(
                values=[self.HEADERS],
                range_name="A1",
            )

        elif existing_headers != self.HEADERS:
            raise ValueError("Google Sheet headers do not match.")
        

    def append_deal(self, worksheet, row):
        self.ensure_headers(worksheet)

        deal_id = str(row[0])

        existing_ids = worksheet.col_values(
            1, value_render_option="UNFORMATTED_VALUE"
        )

        if deal_id in [str(value) for value in existing_ids]:
            return

        return worksheet.append_row(
            row, value_input_option="RAW"
        )
