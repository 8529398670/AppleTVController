"""The devices in the house: finding them, staying connected to them, and what
happens when one of them does something.

- driver.py says what any kind of device offers. apple.py is the one kind there
  is so far (Apple TVs and HomePods, through pyatv). Another kind is another
  Driver in hub.DRIVERS.
- discovery.py hears devices announce themselves on the home network.
- hub.py keeps one live connection per device and turns what a device reports
  into events.
- runner.py carries out steps: what scenes, schedules and automations are made
  of. rules.py decides which automations an event sets off, schedules.py which
  schedules are due, and recorder.py writes the history.

All of it lives on the server's event loop, since pyatv does. A route runs in a
worker thread and goes through Hub.call; what has to be written to the database
goes to a worker thread through Hub.later, in order.
"""
