"""
Creates SAMPLE parking history (parking_history.csv) so that the analytics
feature has data to work on. The data is SIMULATED (not real) - it uses the
same ParkingLot class, so slots and fees are calculated by our own code.
Run once:  python generate_sample_data.py
"""
import random
from datetime import datetime, timedelta
from smart_parking import ParkingLot, append_history, ACTIVE_HEADER, HISTORY_HEADER
import csv

random.seed(26)                       # same data every time
START_DAY = datetime(2026, 11, 15)    # 14 days of history
DAYS = 14
STAYS_PER_DAY = 26

# peak entry hours get more weight (office rush and evening shopping)
HOURS = list(range(7, 22))
WEIGHTS = [3, 8, 10, 9, 5, 4, 5, 4, 3, 5, 9, 10, 7, 4, 2]

letters = "ABCDEFGHJKLMNPRSTUVWXYZ"
plates = []
for i in range(70):               # pool of 70 regular vehicles
    plates.append("DL" + str(random.randint(1, 9)) + "C" + random.choice(letters) +
                  random.choice(letters) + str(random.randint(1000, 9999)))

# 1. create stays: (entry, exit, plate, type)
stays = []
for day in range(DAYS):
    for _ in range(STAYS_PER_DAY):
        hour = random.choices(HOURS, WEIGHTS)[0]
        entry = START_DAY + timedelta(days=day, hours=hour,
                                      minutes=random.randint(0, 59))
        hours_stay = random.choice([0.5, 1, 1.5, 2, 2, 3, 3, 4, 5, 6, 8, 9])
        exit_time = entry + timedelta(hours=hours_stay, minutes=random.randint(0, 25))
        plate = random.choice(plates)
        vtype = "Car" if plates.index(plate) % 10 < 7 else "Bike"
        stays.append((entry, exit_time, plate, vtype))

# 2. turn into events and replay them through the ParkingLot
events = []
for entry, exit_time, plate, vtype in stays:
    events.append((entry, "in", plate, vtype))
    events.append((exit_time, "out", plate, vtype))
events.sort(key=lambda e: (e[0], e[1] == "in"))   # exits first on a tie

lot = ParkingLot()
history = []
for when, kind, plate, vtype in events:
    if kind == "in":
        lot.check_in(plate, vtype, now=when)       # fails silently if full/duplicate
    else:
        ok, msg, record = lot.check_out(plate, now=when)
        if ok:
            history.append(record)

with open("parking_history.csv", "w", newline="") as f:
    csv.writer(f).writerow(HISTORY_HEADER)
for record in history:
    append_history(record)
with open("parking_data.csv", "w", newline="") as f:
    csv.writer(f).writerow(ACTIVE_HEADER)

print(len(history), "sample history records written to parking_history.csv")
