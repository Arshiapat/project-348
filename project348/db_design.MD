CREATE TABLE tracker_location(
   id integer PRIMARY KEY,
   name text UNIQUE,
   latitude real,
   longitude real
);

CREATE TABLE tracker_trigger(
   id integer PRIMARY KEY,
   name text UNIQUE,
   category text  -- environmental, weather, activity, or emotional
);

CREATE TABLE tracker_symptomentry(
   id integer PRIMARY KEY,
   user_id integer,      -- foreign key to auth_user.id
   location_id integer,  -- foreign key to tracker_location.id
   entry_date date,
   symptom_type text,    -- wheezing, cough, shortness of breath, or chest tightness
   severity integer,     -- 1 to 10, checked by the app's form
   notes text
);

CREATE TABLE tracker_symptomentrytrigger(
   id integer PRIMARY KEY,
   entry_id integer,    -- foreign key to tracker_symptomentry.id (deleted with the entry)
   trigger_id integer,  -- foreign key to tracker_trigger.id
   UNIQUE (entry_id, trigger_id)
);

-- Not in use
CREATE TABLE tracker_inhaleruse(
   id integer PRIMARY KEY,
   user_id integer,  -- foreign key to auth_user.id
   used_at datetime,
   puffs integer
);

-- Not in use
CREATE TABLE tracker_airqualityreading(
   id integer PRIMARY KEY,
   location_id integer,  -- foreign key to tracker_location.id
   reading_date date,
   pm2_5 real,
   pm10 real,
   ozone real,
   no2 real,
   us_aqi integer,
   UNIQUE (location_id, reading_date)
);