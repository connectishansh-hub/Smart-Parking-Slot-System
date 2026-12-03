"""
Simple test script for the Smart Parking System.
Run:  python test_parking.py
Each test prints PASS or FAIL.
"""
from datetime import datetime, timedelta
from smart_parking import (ParkingLot, Car, Bike, is_valid_plate, clean_plate,
                           SLOTS_PER_ZONE)

results = []


def check(number, name, expected, actual):
    status = "PASS" if expected == actual else "FAIL"
    results.append(status)
    print("Test " + str(number) + ": " + name)
    print("   expected =", expected, "| actual =", actual, "->", status)


t0 = datetime(2026, 11, 29, 10, 0, 0)

# 1 normal check-in goes to nearest slot
lot = ParkingLot()
ok, msg, slot = lot.check_in("DL01AB1234", "Car", now=t0)
check(1, "Normal car check-in gets nearest slot F1-A1", (True, "F1-A1"), (ok, slot.label()))

# 2 bike goes to zone B
ok, msg, slot = lot.check_in("DL02XY9999", "Bike", now=t0)
check(2, "Bike is placed in Zone B", "F1-B1", slot.label())

# 3 duplicate check-in is rejected
ok, msg, slot = lot.check_in("DL01AB1234", "Car", now=t0)
check(3, "Duplicate plate rejected", False, ok)

# 4 locate existing and missing vehicle
found = lot.locate("DL01AB1234")
check(4, "Locate parked vehicle", "F1-A1", found.label())
check(5, "Locate missing vehicle", None, lot.locate("HR26ZZ0000"))

# 6 billing: 2 hrs 10 min -> 3 billed hours -> Rs 60 (car, no discount)
ok, msg, rec = lot.check_out("DL01AB1234", now=t0 + timedelta(hours=2, minutes=10))
check(6, "Car 2h10m billed 3 hrs = Rs 60", (3, 60), (rec["hours"], rec["fee"]))

# 7 boundary: stay of 5 minutes billed as minimum 1 hour
ok, msg, rec = lot.check_out("DL02XY9999", now=t0 + timedelta(minutes=5))
check(7, "Bike 5 minutes -> minimum 1 hr = Rs 10", (1, 10), (rec["hours"], rec["fee"]))

# 8 long stay discount: car 6 hours = 120 - 10% = 108
lot.check_in("DL03LS0006", "Car", now=t0)
ok, msg, rec = lot.check_out("DL03LS0006", now=t0 + timedelta(hours=6))
check(8, "Car 6 hrs gets 10% discount -> Rs 108", (120, 12, 108), (6 * 20, rec["discount"], rec["fee"]))

# 9 daily cap: car 10 hours = 200 -> capped at 150 -> discount 15 -> 135
lot.check_in("DL04CP0010", "Car", now=t0)
ok, msg, rec = lot.check_out("DL04CP0010", now=t0 + timedelta(hours=10))
check(9, "Car 10 hrs hits daily cap Rs 150 -> Rs 135", 135, rec["fee"])

# 10 lot full: fill all car slots (3 floors x 5 = 15) then try one more
lot = ParkingLot()
for i in range(15):
    lot.check_in("DL05FU" + str(1000 + i), "Car", now=t0)
ok, msg, slot = lot.check_in("DL05FU9999", "Car", now=t0)
check(10, "16th car when Zone A is full", (False, None), (ok, slot))

# 11 bikes still allowed when car zone full
ok, msg, slot = lot.check_in("DL06BK1111", "Bike", now=t0)
check(11, "Bike allowed when cars are full", True, ok)

# 12 slot freed after check-out is reused
lot.check_out("DL05FU1000", now=t0 + timedelta(hours=1))
ok, msg, slot = lot.check_in("DL05FU9999", "Car", now=t0 + timedelta(hours=1))
check(12, "Freed slot F1-A1 is reused", "F1-A1", slot.label())

# 13 check-out of unknown vehicle
ok, msg, rec = lot.check_out("NOTHERE123")
check(13, "Check-out of unknown vehicle", False, ok)

# 14 remove log clears slot without bill
check(14, "Admin remove log", (True, False), (lot.remove_log("DL06BK1111"), lot.remove_log("DL06BK1111")))

# 15-18 plate validation
check(15, "Valid plate DL01AB1234", True, is_valid_plate(clean_plate("dl 01-ab 1234")))
check(16, "Too short plate 'AB1'", False, is_valid_plate("AB1"))
check(17, "Only digits '123456789'", False, is_valid_plate("123456789"))
check(18, "Symbols 'DL01@B1234'", False, is_valid_plate("DL01@B1234"))

# 19 inheritance
check(19, "Car and Bike inherit zone/rate", ("A", 20, "B", 10),
      (Car("X1").zone, Car("X1").rate_per_hour, Bike("X1").zone, Bike("X1").rate_per_hour))

print("\nSummary:", results.count("PASS"), "passed,", results.count("FAIL"), "failed out of", len(results))
