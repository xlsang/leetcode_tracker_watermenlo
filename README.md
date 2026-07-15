# leetcode_tracker_watermelon

A personal, single-click tracker that logs daily programming practice against a 3-a-day goal and visualizes your streaks and progress through a watermelon-themed dashboard.

## Getting started

On Windows, just run:

```
run.bat
```

This creates a virtual environment, installs dependencies, and opens the app at [http://127.0.0.1:5000](http://127.0.0.1:5000).

Manually:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## Adding a new category

Categories (e.g. `SQL`, `Python`, `C#`) are defined in one place — no database changes needed.

1. Open [app.py](app.py) and find the `CATEGORIES` list near the top:

   ```python
   CATEGORIES = ["SQL", "Python", "C#"]
   ```

2. Add your new category to the list, e.g.:

   ```python
   CATEGORIES = ["SQL", "Python", "C#", "JavaScript"]
   ```

3. Restart the app. The new category will automatically appear on the tracker and dashboard, and past logs are unaffected.

To remove a category, delete it from the list the same way. Existing log entries for that category stay in the database but won't show up in the UI counts going forward.
