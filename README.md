# Procurement

Django procurement workspace for Petroleum Marine Services, styled after the
PMS Drive dashboard and login design.

## Login

The first page is `http://127.0.0.1:8000/login/`; every other page requires
sign-in. A local development account exists:

- Employee ID: `admin`
- Password: `Procurement#2026`

Change it with `python3 manage.py changepassword admin`. To create your own
account, run `python3 manage.py createsuperuser`.

## Modules

The navbar contains:

| Module | Route | State |
| --- | --- | --- |
| Dashboard | `/` | Operations, PO, spend, and expiring-doc overview |
| Purchasing (Operations) | `/purchasing/` | Operation vendor list, tender cycle edit, evaluation (`4.png`), F3/QP16 print (`5.png`) |
| Task Requests (RFQ) | `/rfq/` | Searchable/filterable RFQ list, create, detail, and edit |
| Purchase Orders | `/orders/` | Full PO tracking (L/C, shipping, clearance, checks) and 7-point Perfect Order evaluation |
| Vendor List | `/vendor-list/` | Paginated vendor list/cards, column chooser, user presets, full profile, create/edit & activities |
| Reports | `/reports/` | Operational and expiring-document reports with CSV export |
| Statistics | `/statistics/` | Breakdowns by department, method, region, vendor status, category, and Perfect Order rate |

All views support Arabic (default) and English via the language toggle in the header (`/i18n/setlang/`).

## Vendor register

The real supplier register lives in `2026.accdb`. Its dropdown values are
normalised into their own tables, and the vendor master only stores foreign
keys:

| Table | Source | Rows |
| --- | --- | --- |
| `VendorType` | `نوع الكراسة` (local/foreign) | 2 |
| `RegistrationStatus` | `موقف التسجيل جديد` | 4 |
| `VendorCategory` | `Categry` (Class A–D) | 4 |
| `Country` | `البلد` | 40+ |
| `ActivityCategory` | `Tasks` main activities | 107 |
| `Activity` | `Tasks sub` sub-activities/services | 846 |
| `Vendor` | `Vendors` master | 8,983 |
| `VendorActivity` | `Vendor VS Tasks` (capacity, brand, origin) | 23,775 source rows (23,357 vendor/activity pairs) |

Load or refresh the register from the Access exports:

```bash
python3 manage.py import_vendors --json-dir resources_content/access/data
```

The supplied `2026.accdb` exposes system tables only to `access-parser`; the
exported Access tables are the available source for this data. The importer
loads only the four vendor/activity exports it needs, not unrelated JSON files.
The current schema permits one row per vendor/activity pair, and the importer
keeps the richest source row for each pair. The export has 104 pairs with
differing registration details; preserving each separately requires a schema
migration. No import has been run against the project database while the app
holds its SQLite lock.
The vendor list at `/vendor-list/` is paginated (52 per page) and searches
supplier ID, both names, email and activity name/code. Each row opens
`/vendor-list/<id>/`, which shows the full register: registration and committee
details, booklet/SAP/CD data, all phone, mobile, fax and email slots, address and
contact person, trade register / tax card / VAT numbers with expiry dates,
capital and currency, the complete agent block, free zone and agency documents,
notes, every registered activity with capacity, brand and origin, and the
vendor's purchase orders.

## Design system

Matched from PMS Drive (login and dashboard):

- Navy `#072949`, deep `#031b33`, sea `#0e5f95`, gold `#f2ae2e`
- Surface `#f2f7fc`, line `#d6e2ef`, ink `#0f2035`, muted `#5a6d82`
- Roboto for UI, IBM Plex Mono for code
- Login: soft blue-to-cream gradient, 460px white card with 22px radius and
  `0 22px 44px #031b331f` shadow, uppercase sea section label
- App: sage-to-blue page gradient, white header with navy active nav pill,
  pastel stat cards, white rounded panels, light footer
- The PMS Offshore logo is stored locally at
  `purchasing/static/purchasing/pms-logo.svg` (replace it when branding changes)

## Run

Dependencies are installed in the local `.pylibs` folder (this machine has no
`python3-venv`):

```bash
export PYTHONPATH=.pylibs
python3 manage.py migrate
python3 manage.py import_vendors --json-dir resources_content/access/data
python3 manage.py import_operations --json-dir resources_content/access/data
python3 manage.py test purchasing
python3 manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000/ and sign in. The Django admin is at `/admin/`.

## Layout

- `config/` – project settings, root URLs, login/logout routes
- `purchasing/` – models, forms, views, templates, admin, seed command
- `db.sqlite3` – local SQLite database (gitignored)
