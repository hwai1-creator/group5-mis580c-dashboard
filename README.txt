IS MARVEL STILL AT ITS PEAK?  (MCU box office dashboard)

Team:      Group 5 - Htoo Tint San Wai, Leslie Cisneros, Manas Kangutkar, Chis Luisi
Audience:  Marvel fans and anyone curious whether the franchise is slowing down
Question:  Is Marvel still at its peak, or has the MCU's success started to decline?
Answer:    Past its peak, but not finished (see "The verdict" at the bottom of the dashboard).

RUN LOCALLY
  1. pip install -r requirements.txt
  2. python app.py
  3. Open http://127.0.0.1:8050

DEPLOY (Render, free tier)
  Build command: pip install -r requirements.txt
  Start command: gunicorn app:server

FILES
  app.py                       The dashboard: data cleaning, charts, layout, callbacks.
  requirements.txt             Python packages.
  assets/style.css             Colors and layout.
  assets/logo.svg              Logo.
  assets/doomsday_banner.svg   Original banner art behind the countdown.
  data/marvel_master.csv       Raw dataset, never edited.
  data/PROVENANCE.json         Data source and every change made to it.

HOW IT WORKS
  - Doomsday countdown (Dec 18, 2026) counts down live in the browser.
  - The MCU phase dropdown updates all four charts and the number cards.
  - Clicking a bar in the phase chart zooms the other charts to that phase.
    Click it again, or press "Clear phase click", to reset.
  - "The verdict" is calculated from the data.

LINKS
  Render URL: (add after deploying)
  GitHub URL: (add after pushing)

AI USE
  We used Claude (an AI assistant) to help plan the charts and
  write and test the code. 

NOTES
  Spider-Man: Brand New Day was added in Python because the dataset predates its
  release. Dollars are not adjusted for inflation. Gross is not profit.
