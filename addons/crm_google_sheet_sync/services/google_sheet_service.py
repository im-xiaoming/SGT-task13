class GoogleSheetService:

    def append_deal(self, worksheet, row):
        deal_id = str(row[0])

        existing_ids = worksheet.col_values(
            1, value_render_option="UNFORMATTED_VALUE"
        )

        if deal_id in [str(value) for value in existing_ids]:
            return

        return worksheet.append_row(
            row, value_input_option="RAW"
        )