# DoseQueue - ENGR 221 class simulation. NOT for real medical use.
# Type what the patient ate and their glucose reading, get an insulin dose.
import csv, heapq, os

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
patients = {}  # hash table: ID -> profile
schedule = []  # min heap: (next due hour, ID)

def new_patient(age_group, weight, sensitivity, carb_ratio):
    return {"age_group": age_group, "weight": weight, "sensitivity": sensitivity,
            "carb_ratio": carb_ratio, "target": 120, "max_dose": 5, "min_gap": 3,
            "last_hour": None, "last_units": 0, "log": None}

def insert(node, hour, record):  # binary search tree, ordered by hour
    if node is None:  # we found an empty spot
        return [hour, record, None, None]  # make a new node: hour, record, left, right
    side = 2 if hour < node[0] else 3  # earlier hours go left, the rest go right
    node[side] = insert(node[side], hour, record)  # keep going down that side
    return node  # give the node back so the parent stays linked

def find(node, hour):  # search the tree for one exact hour
    if node is None:  # ran out of tree, so the hour is not there
        return None  # nothing found
    if hour == node[0]:  # this node has the hour we want
        return node[1]  # give back its record
    return find(node[2] if hour < node[0] else node[3], hour)  # look left if earlier, else right

def remove(node, hour):  # delete one reading by its hour
    if node is None:  # hour is not in the tree
        return None  # nothing to delete
    if hour < node[0]:  # the hour is earlier than this node
        node[2] = remove(node[2], hour)  # delete from the left side
    elif hour > node[0]:  # the hour is later than this node
        node[3] = remove(node[3], hour)  # delete from the right side
    elif node[2] is None:  # found it, and it has no left child
        return node[3]  # the right child takes its place
    elif node[3] is None:  # found it, and it has no right child
        return node[2]  # the left child takes its place
    else:  # found it, and it has two children
        small = node[3]  # start at the right child
        while small[2]:  # keep going left to find the next hour in order
            small = small[2]  # step left
        node[0], node[1] = small[0], small[1]  # copy that next hour and record up here
        node[3] = remove(node[3], small[0])  # delete the copy lower down
    return node  # give the node back so the parent stays linked

def show(node, start=0, end=24):  # in-order traversal, only hours start to end
    if node:  # stop at an empty spot
        if node[0] > start:  # the left side can only matter if this hour is past start
            show(node[2], start, end)  # print the earlier hours first
        if start <= node[0] <= end:  # only print hours inside the range
            print(f"   hour {node[0]:g}: {node[1]}")  # print this reading
        if node[0] <= end:  # the right side can only matter if this hour is not past end
            show(node[3], start, end)  # print the later hours last

def calc_dose(p, glucose, carbs, hour):
    if glucose < 70:
        return 0, "LOW blood sugar, no insulin"
    active = 0
    if p["last_hour"] is not None:
        passed = hour - p["last_hour"]
        if passed < p["min_gap"]:
            return 0, "too soon since last dose"
        active = p["last_units"] * max(0, 1 - passed / 4)  # wears off in 4 hours
    meal = carbs / p["carb_ratio"]
    correction = (glucose - p["target"]) / p["sensitivity"]
    dose = meal + correction - active
    if dose > p["max_dose"]:
        return p["max_dose"], "capped at the doctor's max"
    return round(max(0, dose), 1), "ok"

def cancel(pid):
    schedule[:] = [item for item in schedule if item[1] != pid]
    heapq.heapify(schedule)

def load_data():  # simglucose virtual patients
    patients["P1"] = new_patient("adult", 70, 50, 10)  # easy example patient
    short = {"adult#001": "adult", "adolescent#001": "teen", "child#001": "child"}
    with open(os.path.join(DATA, "patients.csv")) as f:
        for row in csv.DictReader(f):
            pid = short[row["Name"]]
            patients[pid] = new_patient(pid, round(float(row["BW"]), 1),
                                        float(row["CF"]), float(row["CR"]))
    with open(os.path.join(DATA, "readings.csv")) as f:
        for row in csv.DictReader(f):
            p = patients[short[row["patient"]]]
            p["log"] = insert(p["log"], float(row["hour"]), f"glucose {row['glucose_mg_dl']}")

def ask_number(question, lowest=0.1):
    while True:
        try:
            value = float(input(question))
            if value >= lowest:
                return value
        except ValueError:
            pass
        print("Please type a number of at least", lowest)

def record_dose(pid, hour, glucose, carbs):  # calculate, log, schedule
    p = patients[pid]
    dose, why = calc_dose(p, glucose, carbs, hour)
    p["log"] = insert(p["log"], hour, f"glucose {glucose:g}, carbs {carbs:g}, insulin {dose}")
    if dose > 0:
        p["last_hour"], p["last_units"] = hour, dose
        cancel(pid)
        heapq.heappush(schedule, (hour + p["min_gap"], pid))
    return dose, why

def give_dose(pid):  # the main thing the program does
    hour = ask_number("Time (hour 0-24): ", 0)
    glucose = ask_number("Glucose (mg/dL): ")
    carbs = ask_number("How much did they eat? (grams of carbs, 0 if nothing): ", 0)
    dose, why = record_dose(pid, hour, glucose, carbs)
    print(f">>> Give {dose} units ({why})")

def more():  # the other data structure operations
    choice = input("2 Add  3 Search  4 Delete  5 Schedule  6 Cancel dose  7 Time range  8 Find hour  9 Delete hour: ")
    if choice == "5":
        print("Next due (hour, patient):", sorted(schedule) or "nothing yet")
        return
    if choice not in ("2", "3", "4", "6", "7", "8", "9"):
        return
    pid = input("Patient ID: ")
    if choice == "2":
        patients[pid] = new_patient(
            input("Age group (adult/teen/child): "),
            ask_number("Weight (kg): "),
            ask_number("Sensitivity (mg/dL per unit): "),
            ask_number("Carb ratio (grams per unit): "))
        cancel(pid)
        print("Added")
    elif pid not in patients:
        print("Not found")
    elif choice == "3":
        p = patients[pid]
        print(f"{p['age_group']}, {p['weight']:g} kg, sensitivity {p['sensitivity']:.1f}, "
              f"carb ratio {p['carb_ratio']:g}")
        show(p["log"])
    elif choice == "4":
        del patients[pid]
        cancel(pid)
        print("Deleted")
    elif choice == "6":
        cancel(pid)
        print("Scheduled dose cancelled")
    elif choice == "8":
        hour = ask_number("Hour to find: ", 0)
        print(find(patients[pid]["log"], hour) or "No reading at that hour")
    elif choice == "9":
        hour = ask_number("Hour to delete: ", 0)
        if find(patients[pid]["log"], hour) is None:
            print("No reading at that hour")
        else:
            patients[pid]["log"] = remove(patients[pid]["log"], hour)
            print("Reading deleted")
    else:
        start = ask_number("From hour: ", 0)
        end = ask_number("To hour: ", 0)
        show(patients[pid]["log"], start, end)

def main():
    load_data()
    while True:
        print("\nPatients:", ", ".join(patients))
        pid = input("Patient ID (m = more, q = quit): ")
        if pid == "q":
            break
        if pid == "m":
            more()
        elif pid in patients:
            give_dose(pid)
        else:
            print("Not found (type m, then 2 to add a patient)")

if __name__ == "__main__":
    main()
