# breathingBuddy

A web app for tracking asthma symptoms. Users log symptom episodes or asthma attacks with their triggers (pollen, smoke, exercise, stress, and so on), then run a filtered report to see how severity and triggers line up.

## Features

**Symptom log (Requirement 1).** Add, edit, and delete symptom entries. Each entry has a date, location, symptom type, severity (1 to 10), notes, and any number of triggers. The location drop-down and trigger checkboxes are built from the database, not hard-coded.

**Symptom report (Requirement 2).** Filter entries by date range, trigger, location, and severity range. The report shows summary statistics (matching entries, average, lowest, and highest severity), how often each trigger appears in the matching entries, and the list of matching entries.

**Not built yet.** Air quality data from the Open-Meteo API (the `AirQualityReading` table exists but is empty), a page for inhaler use (the `InhalerUse` table exists but has no page), and user login.

## Tech stack

- Python 3 and Django 5.2
- SQLite (relational database, Django's default)
- HTML and CSS templates, no JavaScript framework

## Database design

| Table | Purpose | Keys |
|---|---|---|
| `auth_user` | Django's built-in user table; one seeded `demo` user | PK `id` |
| `tracker_location` | Places where symptoms can be logged | PK `id`; `name` unique |
| `tracker_trigger` | Things that can set off symptoms | PK `id`; `name` unique |
| `tracker_symptomentry` | Main table: one logged symptom episode | PK `id`; FK `user_id`, FK `location_id` |
| `tracker_symptomentrytrigger` | Link table: which triggers apply to which entry | PK `id`; FK `entry_id`, FK `trigger_id`; (`entry_id`, `trigger_id`) unique |
| `tracker_inhaleruse` | Each time the inhaler was used | PK `id`; FK `user_id` |
| `tracker_airqualityreading` | One day of air quality for one location | PK `id`; FK `location_id`; (`location_id`, `reading_date`) unique |

Relationships: one user has many entries, one location has many entries, and entries and triggers are many-to-many through the link table. Deleting an entry also deletes its link rows. The severity range of 1 to 10 is enforced by the app's form validation, not by a database constraint.

## Setup and run

Requires Python 3.10 or newer.

```
pip install django
cd project348
python3 manage.py migrate
python3 manage.py seed_data
python3 manage.py runserver
```

Then open http://127.0.0.1:8000/.

| Page | URL |
|---|---|
| Symptom log | `/` |
| Add entry | `/entries/new/` |
| Report | `/report/` |
| Stage 1 hello world | `/hello/` |
| Admin (run `python3 manage.py createsuperuser` first) | `/admin/` |

Other commands:

```
python3 manage.py seed_data --reset   # recreate the sample entries
python3 manage.py test tracker        # run the tests
```

`seed_data` creates the demo user, 3 locations, 8 triggers, 14 sample entries, and a few inhaler uses.

## Project structure

```
project348/
  manage.py
  project348/            project settings and root URLs
  hello_world/           Stage 1 hello world page
  tracker/
    models.py            the database tables
    forms.py             entry form and report filter form
    views.py             add/edit/delete views and the report view
    urls.py              URL routes
    templates/tracker/   HTML templates
    management/commands/seed_data.py   sample data
    tests.py             automated tests
```

## AI Usage

- Which AI tools were used
  
  I used Claude to generate code snippets and sample data. I also used it to learn about Django functions and terminology
  since I don't have much prior experience with this framework.

- What tasks the AI assisted with
  
  I went into the conversation with my idea for an app aimed at helping people with asthma log their symptoms and assess how air quality
  affects their asthma. AI assisted with breaking down the specific relationships between tables we would need to support this functionality.
  AI also assisted in creating the UI design.
  
- How the student verified or modified the AI-generated output
  
  I tested any output code by manually testing the app functionality. I tested adding/editing/deleting data in the main table where
  users log their symptoms. I also tested filtering the table on different values such as symptom trigger, location, or date range.
  I also verified output code by asking clarifying questions about it to understand Django. I used it to explain error messages as
  well, because I initially had some trouble getting the web app to display.
  
