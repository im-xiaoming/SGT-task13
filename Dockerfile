FROM odoo:19

USER root

RUN python3 -m pip install --no-cache-dir --no-deps \
    --target=/opt/odoo-python \
    "gspread>=6,<7" \
    "google-auth>=2,<3" \
    "google-auth-oauthlib>=1,<2" \
    "requests-oauthlib>=1.3,<3" \
    "oauthlib>=3,<4" \
    "pyasn1>=0.6,<0.7" \
    "pyasn1-modules>=0.4,<0.5"

ENV PYTHONPATH=/opt/odoo-python

USER odoo
