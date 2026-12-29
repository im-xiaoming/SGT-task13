# Odoo CRM → Google Sheets Synchronization

## 1. Project purpose

Build a custom Odoo 19 addon that synchronizes CRM deals (Odoo
`crm.lead` records) to a Google Sheet used for monitoring and reporting.

The primary business goal is to make deal information created in Odoo
available in a shared Google Sheets view without requiring salespeople
or managers to manually copy data.

The intended workflow is:

1.  A salesperson creates a Deal in Odoo CRM through a custom Wizard.
2.  Odoo creates the corresponding `crm.lead` record.
3.  The system creates a synchronization job for that Deal.
4.  A background process sends the Deal information to Google Sheets.
5.  The Google Sheet receives a new row containing the required business
    fields.
6.  Odoo records whether synchronization succeeded or failed.
7.  If Google Sheets is temporarily unavailable, the Deal must still be
    created successfully in Odoo. The synchronization can be retried
    later.

**Important reliability requirement:** Google Sheets errors must not
roll back or prevent the creation of the CRM Deal. Odoo is the source of
truth; Google Sheets is an external monitoring destination.

------------------------------------------------------------------------

## 2. Business requirements

### 2.1 Source and destination

  Item                Requirement
  ------------------- --------------------------------------------------
  Source system       Odoo 19 CRM
  Source model        `crm.lead`
  Destination         Google Sheets
  Trigger             Deal creation through a custom Odoo Wizard
  Main purpose        Deal monitoring and reporting
  Direction           Odoo → Google Sheets
  Expected behavior   Asynchronous synchronization with retry handling

### 2.2 Google Sheet columns

The target Google Sheet should contain these columns:

  -----------------------------------------------------------------------------
  Column                  Intended value          Likely Odoo source
  ----------------------- ----------------------- -----------------------------
  Deal ID                 Unique Odoo Deal        `crm.lead.id`
                          identifier              

  Deal Name               Deal/opportunity title  `crm.lead.name`

  Contact                 Related contact/person  `crm.lead.partner_id` and/or
                          or company              contact fields

  Phone                   Contact phone number    `crm.lead.phone` or related
                                                  partner phone

  Email                   Contact email           `crm.lead.email_from` or
                                                  related partner email

  Amount                  Expected deal revenue   `crm.lead.expected_revenue`

  Salesperson             Assigned salesperson    `crm.lead.user_id`

  Event                   Event name or related   Custom field or existing
                          event                   related model

  Event Location          Event venue/location    Custom field or existing
                                                  related model

  Created Date            Deal creation date      `crm.lead.create_date`

  Sync Odoo2 Status       Synchronization         Custom synchronization status
                          result/status           field
  -----------------------------------------------------------------------------

**Field-mapping note:** `Event` and `Event Location` may not exist as
standard `crm.lead` fields. Before implementing the final mapping,
confirm whether the current Odoo database already has equivalent custom
fields or a related event model. If not, add appropriate fields or map
them from the correct business model. Do not assume the technical field
names before checking the database.

### 2.3 Functional requirements

-   A user can create a Deal using the custom Wizard.
-   The Wizard creates a normal Odoo CRM record (`crm.lead`).
-   A synchronization job is created for the new Deal.
-   The job is processed in the background rather than making the user
    wait for the Google API request.
-   Successful synchronization appends a row to the configured Google
    Sheet.
-   The Deal's synchronization status is updated.
-   A failed Google Sheets request does not prevent the Odoo Deal from
    being created.
-   Failed jobs retain useful error information.
-   Failed jobs can be retried.
-   A retry limit prevents a permanently failing job from being retried
    forever.
-   Duplicate rows should be avoided, especially when a request times
    out after Google Sheets has accepted it but before Odoo receives the
    response.

------------------------------------------------------------------------

## 3. Technical environment

### 3.1 Development machine

-   Operating system: macOS
-   Project directory: `~/Desktop/odoo-google-sheet-sync`

### 3.2 Docker services

The project runs Odoo and PostgreSQL using Docker Compose.

  Service      Container name        Image           Purpose
  ------------ --------------------- --------------- ------------------
  Odoo         `google-sheet-odoo`   `odoo:19`       Odoo application
  PostgreSQL   `google-sheet-db`     `postgres:16`   Odoo database

Odoo is exposed at `http://localhost:8069`.

### 3.3 Docker Compose configuration

The current Compose setup is:

``` yaml
services:
  db:
    image: postgres:16
    container_name: google-sheet-db
    environment:
      POSTGRES_DB: postgres
      POSTGRES_USER: odoo
      POSTGRES_PASSWORD: odoo
    volumes:
      - ./data/postgres:/var/lib/postgresql/data
    restart: unless-stopped

  odoo:
    image: odoo:19
    container_name: google-sheet-odoo
    image: odoo:19
    depends_on:
      - db
    ports:
      - "8069:8069"
    environment:
      HOST: db
      USER: odoo
      PASSWORD: odoo
    volumes:
      - ./config:/etc/odoo
      - ./addons:/mnt/extra-addons
      - ./data/odoo:/var/lib/odoo
    restart: unless-stopped
```

The `./addons:/mnt/extra-addons` bind mount makes addon files on the Mac
available inside the Odoo container. Changes to host files are reflected
in the container without rebuilding the image. Restarting Odoo may still
be necessary when Python modules need to be reloaded.

### 3.4 Odoo configuration

File on the host: `config/odoo.conf`

``` ini
[options]
db_host = db
db_port = 5432
db_user = odoo
db_password = odoo
addons_path = /usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons
admin_passwd = [configured Odoo master password]
```

The important setting is `addons_path`, which includes both Odoo's
built-in addons and the custom addon directory.

**Security note:** Keep actual passwords and credentials out of Git,
README files, screenshots, and shared project documentation. Use
placeholders in documentation and environment-specific secret storage
for real credentials.

------------------------------------------------------------------------

## 4. Custom addon structure

### 4.1 Addon technical name

`crm_google_sheet_sync`

### 4.2 Current directory structure

``` text
odoo-google-sheet-sync/
├── docker-compose.yml
├── config/
│   └── odoo.conf
├── addons/
│   └── crm_google_sheet_sync/
│       ├── __init__.py
│       ├── __manifest__.py
│       ├── data/
│       ├── models/
│       │   └── __init__.py
│       ├── security/
│       ├── tests/
│       ├── views/
│       └── wizard/
│           └── __init__.py
├── data/
│   ├── odoo/
│   └── postgres/
└── README.md
```

The `data`, `security`, `tests`, and `views` directories are currently
placeholders. They will be populated as the addon is implemented.

### 4.3 Current manifest

File: `addons/crm_google_sheet_sync/__manifest__.py`

``` python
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
    "depends": ["crm"],
    "data": [],
    "installable": True,
    "application": True,
}
```

The addon depends on Odoo's `crm` module.

### 4.4 Current Python initialization files

Root `__init__.py`:

``` python
from . import models
from . import wizard
```

`models/__init__.py`:

``` python
from . import crm_lead
```

`wizard/__init__.py` currently exists and is empty. It will import the
custom Wizard when that file is implemented.

### 4.5 Current CRM model extension

File: `addons/crm_google_sheet_sync/models/crm_lead.py`

``` python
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
```

This extends the standard CRM model with a field to represent the Google
Sheets synchronization status.

Potential future improvements: - Define whether existing records should
default to `pending` or whether only newly queued records should receive
that status. - Add a timestamp for the most recent synchronization
attempt. - Add a reference to the related synchronization job. - Expose
the status in the CRM form/list views if useful. - Decide whether a
separate status such as `processing` is needed.

------------------------------------------------------------------------

## 5. Proposed architecture

The recommended design separates Deal creation from external Google
Sheets communication.

### 5.1 Main components

  -----------------------------------------------------------------------
  Component                           Responsibility
  ----------------------------------- -----------------------------------
  Custom Deal Wizard                  Collect input and create the CRM
                                      Deal

  `crm.lead` extension                Store synchronization status and
                                      useful synchronization metadata

  Sync Queue model                    Store pending jobs, attempts,
                                      errors, and processing state

  Google Sheets service               Authenticate and communicate with
                                      the Google Sheets API

  Scheduled action (`ir.cron`)        Process pending jobs in the
                                      background

  Views                               Display configuration, job status,
                                      and operational information

  Security rules                      Control access to configuration and
                                      queue records
  -----------------------------------------------------------------------

### 5.2 High-level flow

``` text
User
  |
  v
Custom Deal Wizard
  |
  v
Create crm.lead
  |
  +--------------------------+
  |                          |
  v                          v
Commit normal Odoo Deal      Create Sync Queue Job
                             |
                             v
                       Background ir.cron
                             |
                             v
                    Google Sheets Service
                             |
                   +---------+---------+
                   |                   |
                Success              Failure
                   |                   |
                   v                   v
            Append/update row    Save error and attempt
                   |                   |
                   v                   v
          Mark status success   Retry later or mark failed
```

The implementation must ensure that Google Sheets network calls are not
a fragile part of the Deal-creation transaction. The job should be
stored in Odoo and processed after the Deal is safely created.

### 5.3 Why use a queue?

Calling Google Sheets directly from the Wizard has several
disadvantages:

-   The user must wait for the external API request.
-   A temporary network issue can interrupt the user-facing operation.
-   A Google API timeout can leave the result uncertain.
-   Retrying from the UI is inconvenient.
-   It is difficult to monitor failures systematically.

A queue provides a durable record of work and allows background
processing, retry handling, and error inspection.

### 5.4 Why use `ir.cron` initially?

For this project, a scheduled Odoo action (`ir.cron`) is the simplest
initial background-processing approach.

It can: - Find pending jobs. - Process a limited batch. - Update each
job's status. - Record failures. - Retry eligible jobs on later runs.

A third-party queue framework such as OCA `queue_job` could be
considered later if workload or concurrency requirements become more
complex. It is not necessary for the first implementation.

------------------------------------------------------------------------

## 6. Proposed synchronization queue model

A separate model is recommended, for example:

`crm.google.sheet.sync.job`

Suggested fields:

  -----------------------------------------------------------------------
  Field                   Type                    Purpose
  ----------------------- ----------------------- -----------------------
  `lead_id`               Many2one → `crm.lead`   Deal to synchronize

  `state`                 Selection               `pending`,
                                                  `processing`,
                                                  `success`, `failed`

  `attempt_count`         Integer                 Number of attempts
                                                  already made

  `max_attempts`          Integer or              Maximum permitted
                          configuration value     attempts

  `last_attempt_at`       Datetime                Most recent processing
                                                  attempt

  `next_retry_at`         Datetime                Earliest time to retry

  `last_error`            Text                    Most recent error
                                                  message

  `google_sheet_row`      Char/Integer, optional  Row identifier if
                                                  returned or tracked

  `idempotency_key`       Char                    Stable identifier used
                                                  to prevent duplicate
                                                  writes

  `create_date`           Datetime                Job creation time

  `write_date`            Datetime                Last update time
  -----------------------------------------------------------------------

These are proposed fields, not yet implemented.

### 6.1 Suggested state meanings

  -----------------------------------------------------------------------
  State                               Meaning
  ----------------------------------- -----------------------------------
  `pending`                           Waiting to be processed

  `processing`                        Currently being processed

  `success`                           Google Sheets synchronization
                                      completed

  `failed`                            No more automatic retries will be
                                      attempted, or the job requires
                                      manual intervention
  -----------------------------------------------------------------------

A distinction may eventually be needed between a retryable failure and a
permanently failed job. This can be represented with a separate field or
additional states.

### 6.2 Retry behavior

A reasonable initial policy:

1.  The cron selects pending jobs whose `next_retry_at` is due.
2.  It marks a job as processing.
3.  It attempts to synchronize the Deal.
4.  On success, it marks the job as successful and updates the CRM Deal
    status.
5.  On failure, it increments the attempt counter and saves the error.
6.  If attempts remain, it returns the job to pending and schedules
    another attempt.
7.  If the maximum is reached, it marks the job failed.

An example backoff policy could be 1 minute, 5 minutes, 15 minutes, and
1 hour. The exact policy should be configurable or finalized during
implementation.

------------------------------------------------------------------------

## 7. Google Sheets integration

### 7.1 API

Use the Google Sheets API v4.

The likely write operation is `spreadsheets.values.append`, which
appends a row to the configured sheet.

The service should map one Odoo Deal into one ordered row matching the
spreadsheet headers.

### 7.2 Authentication

A Google Cloud service account is a suitable option for a
server-to-server integration.

Expected setup:

1.  Create or select a Google Cloud project.
2.  Enable the Google Sheets API.
3.  Create a service account.
4.  Generate a service-account credential file.
5.  Share the target Google Sheet with the service-account email
    address, granting appropriate edit access.
6.  Configure the Odoo addon with the spreadsheet ID and target
    sheet/range.
7.  Keep the credential file outside source control.

Do not commit the service-account JSON key to Git. Prefer a protected
server-side path or secret-management mechanism. Restrict file
permissions and avoid printing credential contents in logs.

### 7.3 Configuration

The addon will need configuration for at least:

-   Google Spreadsheet ID.
-   Sheet/tab name or append range.
-   Authentication credential location or secure credential source.
-   Enabled/disabled setting.
-   Optional retry settings and batch size.

The configuration can be implemented using `res.config.settings` and
system parameters, or a dedicated configuration model. The final choice
should consider access control and secret handling.

### 7.4 Row mapping

The service should build a row in the same order as the spreadsheet
columns:

``` text
Deal ID
Deal Name
Contact
Phone
Email
Amount
Salesperson
Event
Event Location
Created Date
Sync Odoo2 Status
```

The mapping should use stable Odoo record values. For example: - Deal
ID: the Odoo record ID. - Deal Name: `name`. - Amount:
`expected_revenue`. - Salesperson: the assigned user's display name. -
Created Date: `create_date`, formatted consistently. - Contact, phone,
and email: use the correct lead/partner fields according to the actual
data model.

Before implementation, verify the exact Odoo 19 field definitions and
the project's custom Event fields.

------------------------------------------------------------------------

## 8. Duplicate prevention and idempotency

A key integration risk is an ambiguous API result:

1.  Odoo sends an append request.
2.  Google Sheets successfully appends the row.
3.  The response is lost or times out.
4.  Odoo believes the request failed and retries.
5.  A duplicate row is appended.

A simple append operation alone cannot guarantee exactly-once behavior.

Possible approaches:

-   Include the unique Odoo Deal ID in every row.
-   Before retrying an ambiguous request, search the sheet for that Deal
    ID, if the expected volume makes this practical.
-   Maintain a synchronization key and a more robust upsert strategy.
-   Consider writing to a known row or using a separate integration
    identifier rather than blindly appending again.

For the initial implementation, at minimum, use the Odoo Deal ID as the
stable identifier and document the duplicate-handling strategy. Do not
claim exactly-once delivery unless the implementation actually
guarantees it.

------------------------------------------------------------------------

## 9. Error handling and observability

The integration should distinguish between: - Authentication errors. -
Missing or invalid spreadsheet ID. - Permission errors. - Invalid range
or sheet name. - Network errors. - Rate limits. - API timeouts. -
Unexpected response or data-mapping errors.

For each failed job, retain: - The Deal reference. - Attempt count. -
Time of last attempt. - Error message. - Next retry time, if applicable.

Avoid logging credentials, access tokens, or sensitive contact data
unnecessarily.

The CRM status field should reflect the latest synchronization
outcome: - `pending`: waiting for synchronization. - `success`:
synchronized successfully. - `failed`: synchronization failed and needs
attention.

A queue record should remain the detailed source of diagnostic
information.

------------------------------------------------------------------------

## 10. User interface plan

### 10.1 Custom Deal Wizard

The Wizard is the intended user-facing way to create a Deal for this
workflow.

It should: - Collect the required Deal and contact information. -
Collect or select Event and Event Location where applicable. - Create a
normal `crm.lead` record. - Create the sync job. - Close or return an
appropriate action after creation.

The Wizard should not wait for Google Sheets to finish.

### 10.2 CRM Deal view

Potential additions: - Google Sheets Sync Status. - Last synchronization
attempt. - Optional action to open the related queue job or inspect its
error.

### 10.3 Sync queue view

Potential list/form views: - Deal. - State. - Attempt count. - Last
attempt. - Next retry. - Last error.

Useful administrative actions: - Retry a failed job. - Requeue a job. -
Inspect the related Deal.

These should be implemented only with suitable access controls.

### 10.4 Settings

An administrator should be able to configure the spreadsheet and
integration behavior without editing Python code.

------------------------------------------------------------------------

## 11. Security and access control

The addon should define access rights for: - Normal CRM users who create
Deals. - CRM managers who inspect synchronization status. - System
administrators who configure Google Sheets credentials and integration
settings.

The queue model should not be freely editable by all users if doing so
could corrupt processing state.

The Google service-account credential should be readable only by the
Odoo process or the intended secret-management mechanism.

------------------------------------------------------------------------

## 12. Implementation roadmap

The following is the proposed development sequence. The current work is
still at the early addon/model stage.

### Phase 1 --- Development environment and addon discovery

-   [x] Create the project directory.
-   [x] Create Docker Compose configuration for Odoo 19 and PostgreSQL
    16.
-   [x] Mount the custom addon directory into `/mnt/extra-addons`.
-   [x] Create `config/odoo.conf`.
-   [x] Set `addons_path` to include `/mnt/extra-addons`.
-   [x] Create the addon folder `crm_google_sheet_sync`.
-   [x] Create the initial manifest and Python initialization files.
-   [x] Confirm that the addon directory is visible inside the Odoo
    container.
-   [x] Restart Odoo during addon discovery troubleshooting.
-   [ ] Confirm that the addon is visible in Apps after updating the
    Apps List.
-   [ ] Confirm that the addon installs successfully.

### Phase 2 --- Extend the CRM model

-   [x] Add `google_sheet_sync_status` to `crm.lead`.
-   [ ] Confirm the field loads after upgrading the addon.
-   [ ] Decide whether to add last-sync timestamp and queue-job
    reference.
-   [ ] Add the status field to the relevant CRM views.

### Phase 3 --- Build the custom Wizard

-   [ ] Create a `TransientModel` for the Deal creation Wizard.
-   [ ] Define the Wizard fields.
-   [ ] Confirm the required contact and Event data mapping.
-   [ ] Implement the action that creates a `crm.lead`.
-   [ ] Add the Wizard form view and action/menu entry.
-   [ ] Test Deal creation in Odoo without Google Sheets integration.

### Phase 4 --- Build the queue model

-   [ ] Create the persistent synchronization job model.
-   [ ] Link each job to a `crm.lead`.
-   [ ] Add state, attempt count, error, and retry scheduling fields.
-   [ ] Create an initial pending job after successful Deal creation.
-   [ ] Add access rights and record rules as appropriate.
-   [ ] Add queue list and form views.

### Phase 5 --- Implement Google Sheets service

-   [ ] Select and install the required Google API client dependencies.
-   [ ] Decide how dependencies will be installed in the Odoo Docker
    environment.
-   [ ] Configure service-account authentication securely.
-   [ ] Add spreadsheet ID and worksheet/range configuration.
-   [ ] Implement the Odoo-to-row data mapping.
-   [ ] Implement the Google Sheets append operation.
-   [ ] Test with a dedicated sample spreadsheet.

### Phase 6 --- Background processing and retries

-   [ ] Implement a queue-processing method.
-   [ ] Add an `ir.cron` scheduled action.
-   [ ] Process jobs in bounded batches.
-   [ ] Update queue and CRM statuses on success.
-   [ ] Save useful error details on failure.
-   [ ] Implement retry scheduling and a maximum-attempt policy.
-   [ ] Ensure one failing job does not stop the rest of the batch.
-   [ ] Consider concurrent processing and locking behavior.

### Phase 7 --- Duplicate prevention

-   [ ] Use the Odoo Deal ID as the stable integration identifier.
-   [ ] Define how ambiguous timeouts are handled.
-   [ ] Implement the selected duplicate-detection or upsert approach.
-   [ ] Test retry behavior after a simulated timeout.

### Phase 8 --- Testing

-   [ ] Test successful Wizard Deal creation.
-   [ ] Test that a queue job is created.
-   [ ] Test successful Google Sheets synchronization.
-   [ ] Test missing or invalid Google credentials.
-   [ ] Test an invalid spreadsheet ID or inaccessible sheet.
-   [ ] Test network/API failure.
-   [ ] Verify that Deal creation succeeds even when Google Sheets
    fails.
-   [ ] Test automatic retry behavior.
-   [ ] Test maximum-attempt behavior.
-   [ ] Test duplicate prevention.
-   [ ] Test permissions for normal users and administrators.

### Phase 9 --- Documentation and delivery

-   [ ] Prepare a sample Google Sheet with the required headers.
-   [ ] Document Google Cloud and service-account setup.
-   [ ] Document addon installation and configuration.
-   [ ] Document the Wizard workflow.
-   [ ] Document retry behavior and troubleshooting.
-   [ ] Add screenshots or a short demo.
-   [ ] Provide the final addon source.
-   [ ] Provide a README and test/demo instructions.

------------------------------------------------------------------------

## 13. Testing scenarios and acceptance criteria

The project should be considered functionally complete when these
scenarios work:

  -----------------------------------------------------------------------
  Scenario                            Expected result
  ----------------------------------- -----------------------------------
  User creates a Deal through the     Odoo creates the CRM Deal
  Wizard                              

  Deal is created successfully        A synchronization job is stored

  Google Sheets is available          A row is written and status becomes
                                      `success`

  Google Sheets is unavailable        Deal remains created; job records
                                      failure

  A temporary error occurs            Job is scheduled for retry

  Retry succeeds                      Job and Deal status become
                                      successful

  All attempts fail                   Job becomes failed and retains the
                                      error

  The same job is retried after an    Duplicate-handling strategy
  ambiguous response                  prevents or detects duplicate
                                      output

  Normal user opens CRM               User can see permitted Deal
                                      information and status

  Administrator opens queue           Administrator can inspect job state
                                      and errors
  -----------------------------------------------------------------------

The most important acceptance criterion is that **external Google Sheets
failure must never cause the Odoo Deal creation to fail**.

------------------------------------------------------------------------

## 14. Decisions still to be finalized

1.  **Database name:** Confirm the actual Odoo database name used by
    this Docker environment.
2.  **Event fields:** Confirm whether Event and Event Location already
    exist in the Odoo database, and identify their technical field
    names.
3.  **Contact mapping:** Decide whether Contact means the related
    `res.partner` name, the lead's contact name, or the company name.
4.  **Google Sheet layout:** Confirm the worksheet/tab name and exact
    column order.
5.  **Authentication storage:** Choose the secure location/mechanism for
    the service-account credential.
6.  **Retry policy:** Finalize retry intervals and maximum attempts.
7.  **Duplicate policy:** Decide how to handle timeouts where Google may
    have accepted the write but Odoo did not receive confirmation.
8.  **Wizard behavior:** Confirm which fields are mandatory and which
    existing Odoo CRM fields should be reused.

------------------------------------------------------------------------

## 15. Current project status

At the time of writing:

-   Docker-based Odoo 19 and PostgreSQL 16 are configured.
-   Odoo is available through `http://localhost:8069`.
-   The custom addon directory is mounted correctly inside the Odoo
    container.
-   The addon manifest and initialization files exist.
-   The CRM model extension file has been created with a Google Sheets
    synchronization status field.
-   The next development work is to verify the addon installation and
    then build the custom Deal Wizard.

**Current implementation boundary:** The project does not yet have a
working Wizard, queue processor, Google API integration, scheduled
action, retry mechanism, or completed views. These are planned
components, not completed features.

------------------------------------------------------------------------

## 16. Suggested repository hygiene

Add a `.gitignore` that excludes local database data, secrets, generated
files, and Python caches. For example:

``` gitignore
# Local Odoo/PostgreSQL data
data/

# Secrets and local configuration
*.env
*service-account*.json
credentials/
secrets/

# Python
__pycache__/
*.py[cod]
*.egg-info/

# Editor and operating-system files
.DS_Store
.vscode/
.idea/
```

Review the ignore rules before committing. If the project needs a
shareable configuration example, commit a sanitized template such as
`config/odoo.conf.example` with placeholder credentials, not the real
local configuration.

------------------------------------------------------------------------

## 17. Guiding design principles

1.  **Odoo is the source of truth.** Google Sheets is a
    reporting/monitoring destination.
2.  **Create the Deal first.** External API availability must not
    determine whether a Deal can be saved.
3.  **Use asynchronous processing.** Keep the user-facing Wizard fast
    and reliable.
4.  **Persist failures.** Do not silently discard synchronization
    errors.
5.  **Retry safely.** Use bounded retries and a duplicate-handling
    strategy.
6.  **Keep credentials secure.** Never commit service-account keys or
    passwords.
7.  **Build incrementally.** Complete and test each addon component
    before moving to the next one.
8.  **Use standard Odoo patterns.** Extend `crm.lead`, use a
    `TransientModel` for the Wizard, a persistent model for jobs, and
    `ir.cron` for background processing.
