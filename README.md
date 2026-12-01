# Iranian Occasions calendar

A subscribable calendar feed with Iranian Mother's Day, Father's Day, Nowruz,
Chaharshanbe Suri, Sizdah Bedar, Tirgan, Mehregan, Shab-e Yalda and
Sepandarmazgan, always covering this year plus the next 3.

## Subscribe

```
https://raw.githubusercontent.com/aaarianme/iranian-calendar/main/iranian-occasions.ics
```

- Mac: Calendar > File > New Calendar Subscription, paste the link, set
  Auto-refresh to Every day, save it to iCloud.
- iPhone: Settings > Calendar > Accounts > Add Account > Other > Add Subscribed Calendar.
- Google Calendar: Other calendars > + > From URL.

## How it stays current

A GitHub Action runs `build_ics.py` on the 1st of every month:

- The window rolls forward each January.
- Mother's Day (20 Jumada al-Thani) and Father's Day (13 Rajab) follow the
  lunar calendar, which Iran sets by moon sighting. The script looks for
  Iran's published dates on bahesab.ir and saves any it finds in
  `official-dates.json`. Until a year is published, it uses a calculated date
  that can be off by one day.
- Solar-calendar occasions are exact.

To correct a date by hand, edit `official-dates.json` and push. Run the
Action from the Actions tab to rebuild right away.

## Run locally

```
pip install -r requirements.txt
python build_ics.py
```
