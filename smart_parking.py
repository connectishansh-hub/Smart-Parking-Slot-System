"""
SMART PARKING SLOT SYSTEM
Course : Computational Thinking and Programming (2026CSAE100)
Project: Python Collaborative Project - Milestone 2

A menu-driven program that allocates parking slots, finds parked vehicles,
generates bills, stores data in CSV files and analyses parking history.
"""

import csv
import math
from datetime import datetime

# ------------------------------------------------------------------
# 1. CONFIGURATION (constants used all over the program)
# ------------------------------------------------------------------
FLOORS = [1, 2, 3]
ZONES = ["A", "B"]            # Zone A = Cars, Zone B = Bikes
SLOTS_PER_ZONE = 5
ACTIVE_FILE = "parking_data.csv"      # vehicles parked right now
HISTORY_FILE = "parking_history.csv"  # vehicles that have left
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
ADMIN_PIN = "1234"                    # needed for "Remove Vehicle Log"
LONG_STAY_HOURS = 5                   # stays above this get a discount
LONG_STAY_DISCOUNT = 0.10             # 10 percent


# ------------------------------------------------------------------
# 2. CLASSES  (Object Modelling - Activity 6)
# ------------------------------------------------------------------
class Vehicle:
    """Parent class. Car and Bike inherit from it."""
    vehicle_type = "Vehicle"
    zone = ""
    rate_per_hour = 0
    daily_cap = 0

    def __init__(self, plate):
        self.__plate = plate          # private attribute (encapsulation)

    def get_plate(self):
        return self.__plate

    def calculate_fee(self, hours):
        """Return (final_fee, discount) for the given billed hours."""
        full_days = hours // 24
        left_hours = hours % 24
        fee = full_days * self.daily_cap
        fee = fee + min(left_hours * self.rate_per_hour, self.daily_cap)
        discount = 0
        if hours > LONG_STAY_HOURS:
            discount = round(fee * LONG_STAY_DISCOUNT)
        return fee - discount, discount


class Car(Vehicle):
    vehicle_type = "Car"
    zone = "A"
    rate_per_hour = 20
    daily_cap = 150


class Bike(Vehicle):
    vehicle_type = "Bike"
    zone = "B"
    rate_per_hour = 10
    daily_cap = 80


def make_vehicle(plate, vehicle_type):
    """Create a Car or a Bike object from the type text."""
    if vehicle_type == "Car":
        return Car(plate)
    return Bike(plate)


class ParkingSlot:
    """One parking space. Knows its position and who is parked in it."""

    def __init__(self, floor, zone, number):
        self.floor = floor
        self.zone = zone
        self.number = number
        self.__vehicle = None         # private
        self.__entry_time = None      # private

    def is_free(self):
        return self.__vehicle is None

    def park(self, vehicle, entry_time):
        self.__vehicle = vehicle
        self.__entry_time = entry_time

    def release(self):
        vehicle, entry_time = self.__vehicle, self.__entry_time
        self.__vehicle = None
        self.__entry_time = None
        return vehicle, entry_time

    def get_vehicle(self):
        return self.__vehicle

    def get_entry_time(self):
        return self.__entry_time

    def label(self):
        return "F" + str(self.floor) + "-" + self.zone + str(self.number)


class ParkingLot:
    """Holds all slots and does the main work of the system."""

    def __init__(self):
        self.slots = []               # list of ParkingSlot, nearest first
        self.plate_index = {}         # dictionary: plate -> ParkingSlot
        for floor in FLOORS:
            for zone in ZONES:
                for number in range(1, SLOTS_PER_ZONE + 1):
                    self.slots.append(ParkingSlot(floor, zone, number))

    # ---- allocation ------------------------------------------------
    def find_free_slot(self, zone):
        """Nearest-first search: lowest floor, then lowest slot number."""
        for slot in self.slots:
            if slot.zone == zone and slot.is_free():
                return slot
        return None

    def check_in(self, plate, vehicle_type, now=None):
        """Returns (success, message, slot)."""
        if now is None:
            now = datetime.now()
        if plate in self.plate_index:
            return False, "Vehicle " + plate + " is already parked.", None
        vehicle = make_vehicle(plate, vehicle_type)
        slot = self.find_free_slot(vehicle.zone)
        if slot is None:
            return False, "Sorry, all " + vehicle_type + " slots are full.", None
        slot.park(vehicle, now)
        self.plate_index[plate] = slot
        return True, "Slot allocated successfully.", slot

    # ---- searching -------------------------------------------------
    def locate(self, plate):
        return self.plate_index.get(plate)      # None if not found

    # ---- check-out and billing -------------------------------------
    def check_out(self, plate, now=None):
        """Returns (success, message, record). record is a dictionary."""
        if now is None:
            now = datetime.now()
        slot = self.plate_index.get(plate)
        if slot is None:
            return False, "Vehicle not found.", None
        vehicle, entry_time = slot.release()
        del self.plate_index[plate]
        seconds = (now - entry_time).total_seconds()
        hours = max(1, math.ceil(seconds / 3600))    # minimum 1 hour
        fee, discount = vehicle.calculate_fee(hours)
        record = {
            "plate": plate, "vtype": vehicle.vehicle_type,
            "floor": slot.floor, "zone": slot.zone, "slot": slot.number,
            "entry_time": entry_time.strftime(TIME_FORMAT),
            "exit_time": now.strftime(TIME_FORMAT),
            "hours": hours, "fee": fee, "discount": discount,
        }
        return True, "Check-out successful.", record

    def remove_log(self, plate):
        """Admin: delete a wrong entry without billing."""
        slot = self.plate_index.get(plate)
        if slot is None:
            return False
        slot.release()
        del self.plate_index[plate]
        return True

    # ---- counting --------------------------------------------------
    def count_occupied(self, floor=None, zone=None):
        count = 0
        for slot in self.slots:
            if floor is not None and slot.floor != floor:
                continue
            if zone is not None and slot.zone != zone:
                continue
            if not slot.is_free():
                count += 1
        return count

    def occupancy_percent(self):
        return round(self.count_occupied() * 100 / len(self.slots))


# ------------------------------------------------------------------
# 3. INPUT VALIDATION
# ------------------------------------------------------------------
def clean_plate(text):
    """Upper-case the plate and remove spaces and hyphens."""
    return text.strip().upper().replace(" ", "").replace("-", "")


def is_valid_plate(plate):
    """6 to 10 characters, letters and digits only, at least one of each."""
    if not (6 <= len(plate) <= 10):
        return False
    if not plate.isalnum():
        return False
    has_letter = any(ch.isalpha() for ch in plate)
    has_digit = any(ch.isdigit() for ch in plate)
    return has_letter and has_digit


# ------------------------------------------------------------------
# 4. FILE HANDLING (CSV)
# ------------------------------------------------------------------
ACTIVE_HEADER = ["plate", "vtype", "floor", "zone", "slot", "entry_time"]
HISTORY_HEADER = ["plate", "vtype", "floor", "zone", "slot",
                  "entry_time", "exit_time", "hours", "fee"]


def save_active(lot, filename=ACTIVE_FILE):
    with open(filename, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(ACTIVE_HEADER)
        for slot in lot.slots:
            if not slot.is_free():
                vehicle = slot.get_vehicle()
                writer.writerow([
                    vehicle.get_plate(), vehicle.vehicle_type,
                    slot.floor, slot.zone, slot.number,
                    slot.get_entry_time().strftime(TIME_FORMAT)])


def load_active(lot, filename=ACTIVE_FILE):
    """Load parked vehicles from the CSV file. Returns number loaded."""
    loaded = 0
    try:
        with open(filename, newline="") as file:
            for row in csv.DictReader(file):
                try:
                    vehicle = make_vehicle(row["plate"], row["vtype"])
                    entry = datetime.strptime(row["entry_time"], TIME_FORMAT)
                    for slot in lot.slots:
                        if (slot.floor == int(row["floor"]) and
                                slot.zone == row["zone"] and
                                slot.number == int(row["slot"])):
                            slot.park(vehicle, entry)
                            lot.plate_index[row["plate"]] = slot
                            loaded += 1
                except (ValueError, KeyError):
                    print("Skipped a damaged row in", filename)
    except FileNotFoundError:
        pass          # first run: no file yet
    return loaded


def append_history(record, filename=HISTORY_FILE):
    """Add one finished stay to the history file."""
    try:
        with open(filename, newline="") as file:
            file_exists = True
    except FileNotFoundError:
        file_exists = False
    with open(filename, "a", newline="") as file:
        writer = csv.writer(file)
        if not file_exists:
            writer.writerow(HISTORY_HEADER)
        writer.writerow([record[name] for name in HISTORY_HEADER])


def load_history(filename=HISTORY_FILE):
    """Read history into a list of dictionaries with proper data types."""
    rows = []
    try:
        with open(filename, newline="") as file:
            for row in csv.DictReader(file):
                try:
                    row["floor"] = int(row["floor"])
                    row["hours"] = int(row["hours"])
                    row["fee"] = int(row["fee"])
                    row["entry_dt"] = datetime.strptime(row["entry_time"], TIME_FORMAT)
                    rows.append(row)
                except (ValueError, KeyError):
                    pass          # ignore damaged rows
    except FileNotFoundError:
        pass
    return rows


# ------------------------------------------------------------------
# 5. DATA ANALYSIS  (computational feature - Activity 7)
# ------------------------------------------------------------------
def count_by(rows, key_function):
    """Count how many rows fall in each group (returns a dictionary)."""
    result = {}
    for row in rows:
        key = key_function(row)
        result[key] = result.get(key, 0) + 1
    return result


def sum_by(rows, key_function):
    """Add up the fee for each group (returns a dictionary)."""
    result = {}
    for row in rows:
        key = key_function(row)
        result[key] = result.get(key, 0) + row["fee"]
    return result


def duration_group(hours):
    if hours <= 1:
        return "Up to 1 hr"
    elif hours <= 3:
        return "2-3 hrs"
    elif hours <= 5:
        return "4-5 hrs"
    else:
        return "Over 5 hrs"


def analyse(rows):
    """Return a dictionary of summary results from the history rows."""
    stats = {}
    stats["total"] = len(rows)
    stats["revenue"] = sum(row["fee"] for row in rows)
    stats["avg_hours"] = round(sum(r["hours"] for r in rows) / len(rows), 2)
    stats["avg_fee"] = round(stats["revenue"] / len(rows), 2)
    stats["unique_vehicles"] = len(set(row["plate"] for row in rows))
    stats["by_type"] = count_by(rows, lambda r: r["vtype"])
    stats["revenue_by_type"] = sum_by(rows, lambda r: r["vtype"])
    stats["by_floor"] = count_by(rows, lambda r: r["floor"])
    stats["revenue_by_floor"] = sum_by(rows, lambda r: r["floor"])
    stats["by_hour"] = count_by(rows, lambda r: r["entry_dt"].hour)
    stats["by_day"] = sum_by(rows, lambda r: r["entry_dt"].strftime("%d %b"))
    stats["by_duration"] = count_by(rows, lambda r: duration_group(r["hours"]))
    stats["peak_hour"] = max(stats["by_hour"], key=stats["by_hour"].get)
    stats["busiest_floor"] = max(stats["by_floor"], key=stats["by_floor"].get)
    return stats


def text_bar(value, biggest, width=30):
    """Draw a bar using # characters."""
    length = round(value * width / biggest) if biggest > 0 else 0
    return "#" * length


def recommend(lot, stats):
    """Rule-based recommendations for the lot manager."""
    tips = []
    percent = lot.occupancy_percent()
    if percent >= 80:
        tips.append("ALERT: Lot is " + str(percent) + "% full. Direct new vehicles to other lots.")
    elif percent >= 50:
        tips.append("Lot is " + str(percent) + "% full. Keep an eye on availability.")
    else:
        tips.append("Lot is only " + str(percent) + "% full. Plenty of space available.")

    # find the floor with the fewest parked vehicles right now
    best_floor = FLOORS[0]
    for floor in FLOORS:
        if lot.count_occupied(floor) < lot.count_occupied(best_floor):
            best_floor = floor
    tips.append("Least crowded floor right now: Floor " + str(best_floor) + ".")

    if stats is not None:
        tips.append("Peak entry hour in history: " + str(stats["peak_hour"]) +
                    ":00. Keep staff ready around this time.")
        share = stats["by_floor"].get(1, 0) * 100 / stats["total"]
        if share > 60:
            tips.append("Floor 1 handles " + str(round(share)) +
                        "% of all parking. Consider sending some vehicles to higher floors.")
        long_stays = stats["by_duration"].get("Over 5 hrs", 0)
        if long_stays * 100 / stats["total"] > 15:
            tips.append("Many long stays (over 5 hrs). Long-stay discount is being used often.")
    return tips


def save_charts(stats, folder="charts"):
    """Save 3 charts as PNG files. Needs matplotlib (optional)."""
    try:
        import os
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed, charts skipped.")
        return False
    os.makedirs(folder, exist_ok=True)

    hours = sorted(stats["by_hour"])
    plt.figure(figsize=(8, 4))
    plt.bar([str(h) + ":00" for h in hours], [stats["by_hour"][h] for h in hours], color="#2E75B6")
    plt.title("Vehicle Entries by Hour of Day")
    plt.xlabel("Hour")
    plt.ylabel("Number of vehicles")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(folder + "/entries_by_hour.png", dpi=150)
    plt.close()

    days = list(stats["by_day"])
    plt.figure(figsize=(8, 4))
    plt.plot(days, [stats["by_day"][d] for d in days], marker="o", color="#C55A11")
    plt.title("Daily Revenue (Rs.)")
    plt.xlabel("Date")
    plt.ylabel("Revenue in Rs.")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(folder + "/daily_revenue.png", dpi=150)
    plt.close()

    floors = sorted(stats["by_floor"])
    plt.figure(figsize=(6, 4))
    plt.bar(["Floor " + str(f) for f in floors], [stats["by_floor"][f] for f in floors],
            color=["#548235", "#BF9000", "#7F7F7F"])
    plt.title("Parking Sessions per Floor")
    plt.ylabel("Number of vehicles")
    plt.tight_layout()
    plt.savefig(folder + "/usage_by_floor.png", dpi=150)
    plt.close()
    return True


# ------------------------------------------------------------------
# 6. MENU FUNCTIONS (what the user sees)
# ------------------------------------------------------------------
def read_plate(prompt):
    """Ask for a plate until a valid one is typed. Empty input cancels."""
    while True:
        text = input(prompt)
        if text.strip() == "":
            return None
        plate = clean_plate(text)
        if is_valid_plate(plate):
            return plate
        print("Invalid plate! Use 6-10 letters/digits with at least one of each (e.g. DL01AB1234).")


def read_vehicle_type():
    while True:
        choice = input("Vehicle type - 1. Car  2. Bike : ").strip()
        if choice == "1":
            return "Car"
        elif choice == "2":
            return "Bike"
        print("Invalid choice! Enter 1 or 2.")


def show_menu():
    print("\n" + "=" * 46)
    print("        SMART PARKING SLOT SYSTEM")
    print("=" * 46)
    print(" 1. Check-In & Allocate Slot")
    print(" 2. View Parking Grid")
    print(" 3. Locate My Vehicle")
    print(" 4. Check-Out & Bill")
    print(" 5. Remove Vehicle Log (Admin)")
    print(" 6. Analytics & Recommendations")
    print(" 7. Exit")
    print("-" * 46)


def do_check_in(lot):
    plate = read_plate("Enter licence plate (blank to cancel): ")
    if plate is None:
        print("Cancelled.")
        return
    vehicle_type = read_vehicle_type()
    success, message, slot = lot.check_in(plate, vehicle_type)
    print(message)
    if success:
        print("  Plate : " + plate + " (" + vehicle_type + ")")
        print("  Slot  : Floor " + str(slot.floor) + ", Zone " + slot.zone +
              ", Slot " + str(slot.number) + "   [" + slot.label() + "]")
        print("  Time  : " + slot.get_entry_time().strftime(TIME_FORMAT))
        save_active(lot)


def do_view_grid(lot):
    print("\nPARKING GRID   ([X] = occupied, [ ] = free)")
    for floor in FLOORS:
        print("\nFloor " + str(floor))
        for zone in ZONES:
            boxes = ""
            for slot in lot.slots:
                if slot.floor == floor and slot.zone == zone:
                    boxes += "[ ] " if slot.is_free() else "[X] "
            kind = "Car " if zone == "A" else "Bike"
            used = lot.count_occupied(floor, zone)
            print("  Zone " + zone + " (" + kind + "): " + boxes +
                  "  " + str(used) + "/" + str(SLOTS_PER_ZONE) + " occupied")
    free = len(lot.slots) - lot.count_occupied()
    print("\nTotal free slots: " + str(free) + " of " + str(len(lot.slots)) +
          "   Occupancy: " + str(lot.occupancy_percent()) + "%")
    if free == 0:
        print("*** PARKING LOT IS FULL ***")


def do_locate(lot):
    plate = read_plate("Enter licence plate to find (blank to cancel): ")
    if plate is None:
        print("Cancelled.")
        return
    slot = lot.locate(plate)
    if slot is None:
        print("Vehicle " + plate + " was not found in the parking lot.")
    else:
        print("Vehicle found!  Floor " + str(slot.floor) + ", Zone " + slot.zone +
              ", Slot " + str(slot.number) + "   [" + slot.label() + "]")
        print("Parked since: " + slot.get_entry_time().strftime(TIME_FORMAT))


def do_check_out(lot):
    plate = read_plate("Enter licence plate for check-out (blank to cancel): ")
    if plate is None:
        print("Cancelled.")
        return
    success, message, record = lot.check_out(plate)
    if not success:
        print(message)
        return
    print("\n----------- PARKING BILL -----------")
    print(" Plate    : " + record["plate"] + " (" + record["vtype"] + ")")
    print(" Slot     : F" + str(record["floor"]) + "-" + record["zone"] + str(record["slot"]))
    print(" Entry    : " + record["entry_time"])
    print(" Exit     : " + record["exit_time"])
    print(" Billed   : " + str(record["hours"]) + " hour(s)")
    if record["discount"] > 0:
        print(" Discount : Rs. " + str(record["discount"]) + " (long stay)")
    print(" TOTAL    : Rs. " + str(record["fee"]))
    print("------------------------------------")
    append_history(record)
    save_active(lot)


def do_remove_log(lot):
    pin = input("Enter admin PIN: ").strip()
    if pin != ADMIN_PIN:
        print("Wrong PIN. Access denied.")
        return
    plate = read_plate("Enter plate whose log must be removed: ")
    if plate is None:
        print("Cancelled.")
        return
    if lot.remove_log(plate):
        save_active(lot)
        print("Log for " + plate + " removed. Slot is now vacant.")
    else:
        print("Vehicle " + plate + " not found.")


def do_analytics(lot):
    rows = load_history()
    if len(rows) == 0:
        print("No history yet. Check out some vehicles first.")
        stats = None
        for tip in recommend(lot, stats):
            print(" * " + tip)
        return
    stats = analyse(rows)
    print("\n=========== PARKING ANALYTICS ===========")
    print(" Total sessions     : " + str(stats["total"]))
    print(" Unique vehicles    : " + str(stats["unique_vehicles"]))
    print(" Total revenue      : Rs. " + str(stats["revenue"]))
    print(" Average stay       : " + str(stats["avg_hours"]) + " hours")
    print(" Average fee        : Rs. " + str(stats["avg_fee"]))
    print("\n Sessions by vehicle type:")
    for name in stats["by_type"]:
        print("   " + name + ": " + str(stats["by_type"][name]) +
              "   (revenue Rs. " + str(stats["revenue_by_type"][name]) + ")")
    print("\n Entries by hour:")
    biggest = max(stats["by_hour"].values())
    for hour in sorted(stats["by_hour"]):
        count = stats["by_hour"][hour]
        print("   " + str(hour).rjust(2) + ":00 | " + text_bar(count, biggest) + " " + str(count))
    print("\n Stay-duration pattern:")
    for name in ["Up to 1 hr", "2-3 hrs", "4-5 hrs", "Over 5 hrs"]:
        print("   " + name.ljust(11) + str(stats["by_duration"].get(name, 0)))
    print("\n RECOMMENDATIONS")
    for tip in recommend(lot, stats):
        print("  * " + tip)
    if input("\nSave charts as PNG files? (y/n): ").strip().lower() == "y":
        if save_charts(stats):
            print("Charts saved in the 'charts' folder.")


# ------------------------------------------------------------------
# 7. MAIN PROGRAM
# ------------------------------------------------------------------
def main():
    lot = ParkingLot()
    loaded = load_active(lot)
    print("Welcome! " + str(loaded) + " parked vehicle(s) loaded from file.")
    while True:
        show_menu()
        choice = input("Enter your choice (1-7): ").strip()
        if choice == "1":
            do_check_in(lot)
        elif choice == "2":
            do_view_grid(lot)
        elif choice == "3":
            do_locate(lot)
        elif choice == "4":
            do_check_out(lot)
        elif choice == "5":
            do_remove_log(lot)
        elif choice == "6":
            do_analytics(lot)
        elif choice == "7":
            save_active(lot)
            print("System Shutdown Successfully. Thank you!")
            break
        else:
            print("Invalid choice, please enter a number from 1 to 7.")


if __name__ == "__main__":
    main()
