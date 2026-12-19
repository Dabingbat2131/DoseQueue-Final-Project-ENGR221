"""DoseQueue: a priority queue scheduler for home injection dosing.

ENGR 221 final project. Student simulation for learning only,
NOT for real medical use. All patients and readings here are made up.

Data structures:
    hash table (dict)  patient ID -> profile
    min heap (heapq)   upcoming doses, soonest on top
    tree (treap)       each patient's readings, sorted by time

Times are minutes since midnight.
"""

import heapq
import random
import timeit

INSULIN_DURATION = 240  # minutes a dose stays active (simplified)


# ---------- Binary search tree of readings ----------

class Node:
    def __init__(self, time, level):
        self.time = time
        self.level = level
        self.priority = random.random()
        self.left = None
        self.right = None


def tree_insert(root, time, level):
    """Insert a reading and return the new root.

    Readings arrive in time order, which would turn a plain BST into a
    linked list (O(n)). Random priorities plus rotations (a "treap")
    keep it balanced, O(log n) on average.
    """
    if root is None:
        return Node(time, level)
    if time < root.time:
        root.left = tree_insert(root.left, time, level)
        if root.left.priority > root.priority:  # rotate right
            child = root.left
            root.left, child.right = child.right, root
            return child
    else:
        root.right = tree_insert(root.right, time, level)
        if root.right.priority > root.priority:  # rotate left
            child = root.right
            root.right, child.left = child.left, root
            return child
    return root


def tree_range(root, start, end):
    """In-order traversal of readings with start <= time <= end."""
    if root is None:
        return
    if root.time > start:
        yield from tree_range(root.left, start, end)
    if start <= root.time <= end:
        yield root.time, root.level
    if root.time <= end:
        yield from tree_range(root.right, start, end)


# ---------- Patients ----------

class Patient:
    def __init__(self, patient_id, target, sensitivity, max_dose, min_interval, carb_ratio=10):
        self.id = patient_id
        self.target = target              # mg/dL        (set by prescriber)
        self.sensitivity = sensitivity    # mg/dL per unit
        self.max_dose = max_dose          # units        (set by prescriber)
        self.min_interval = min_interval  # minutes      (set by prescriber)
        self.carb_ratio = carb_ratio      # grams per unit
        self.readings = None              # root of the reading tree
        self.doses = []                   # (time, units) actually given

    def active_insulin(self, now):
        """Insulin still working, assuming it wears off in a straight line."""
        return sum(units * (1 - (now - time) / INSULIN_DURATION)
                   for time, units in self.doses
                   if now - time < INSULIN_DURATION)

    def calculate_dose(self, level, now, carbs=0):
        if level < 70:
            return 0.0  # low blood sugar
        if self.doses and now - self.doses[-1][0] < self.min_interval:
            return 0.0  # blocked: too soon
        dose = (carbs / self.carb_ratio + (level - self.target) / self.sensitivity
                - self.active_insulin(now))
        return round(max(0.0, min(dose, self.max_dose)), 2)


# ---------- Scheduler ----------

class DoseQueue:
    def __init__(self):
        self.patients = {}   # hash table
        self.heap = []       # (due_time, patient_id)
        self.scheduled = {}  # patient_id -> the one due time that is valid

    # insert
    def add_patient(self, patient):
        self.patients[patient.id] = patient

    def log_reading(self, patient_id, time, level):
        patient = self.patients[patient_id]
        patient.readings = tree_insert(patient.readings, time, level)

    def schedule(self, patient_id, due_time):
        self.scheduled[patient_id] = due_time
        heapq.heappush(self.heap, (due_time, patient_id))

    # delete
    def cancel(self, patient_id):
        # "Lazy deletion": the old heap entry is skipped when it reaches the top.
        self.scheduled.pop(patient_id, None)

    def remove_patient(self, patient_id):
        self.cancel(patient_id)
        self.patients.pop(patient_id, None)

    # search
    def find_patient(self, patient_id):
        return self.patients.get(patient_id)

    def find_readings(self, patient_id, start, end):
        return list(tree_range(self.patients[patient_id].readings, start, end))

    def pop_next(self):
        """Return (due_time, patient_id) for the soonest dose, or None."""
        while self.heap:
            due, patient_id = heapq.heappop(self.heap)
            if self.scheduled.get(patient_id) == due:
                del self.scheduled[patient_id]
                return due, patient_id
        return None

    # traverse
    def full_schedule(self):
        return sorted((due, pid) for pid, due in self.scheduled.items())


# ---------- Demo ----------

def clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def simulate_day(queue):
    """Give each due patient a fake sensor reading and dose them."""
    print("--- Simulated day ---")
    while (item := queue.pop_next()) is not None:
        now, patient_id = item
        if now >= 24 * 60:
            continue
        patient = queue.find_patient(patient_id)
        level = random.randint(80, 280)  # stand-in for the glucose patch
        queue.log_reading(patient_id, now, level)
        carbs = random.choice([0, 30, 45])  # what they ate
        dose = patient.calculate_dose(level, now, carbs)
        if dose > 0:
            patient.doses.append((now, dose))
        print(f"{clock(now)}  {patient_id:<7} glucose {level:>3}  carbs {carbs:>2}  dose {dose:>5} u")
        queue.schedule(patient_id, now + patient.min_interval)


def check_limits(queue):
    for patient in queue.patients.values():
        for time, units in patient.doses:
            assert 0 <= units <= patient.max_dose
        for (first, _), (second, _) in zip(patient.doses, patient.doses[1:]):
            assert second - first >= patient.min_interval
    print("All doses stayed within prescriber limits.")


def compare_speed():
    print("\n--- Finding the next due dose (1000 lookups) ---")
    for n in (1_000, 10_000, 100_000):
        times = [random.random() for _ in range(n)]
        heap = times.copy()
        heapq.heapify(heap)
        list_time = timeit.timeit(lambda: min(times), number=1000)
        heap_time = timeit.timeit(lambda: heap[0], number=1000)
        print(f"n={n:>7}:  list O(n) {list_time:.4f}s   heap O(1) {heap_time:.6f}s")


def main():
    random.seed(221)  # same output every run, handy for presenting
    queue = DoseQueue()

    # id, target, sensitivity, max dose, min minutes between doses
    queue.add_patient(Patient("adult1", 120, 40, 4.0, 240))
    queue.add_patient(Patient("teen1", 120, 50, 3.0, 300))
    queue.add_patient(Patient("child1", 130, 80, 1.5, 360))

    queue.schedule("adult1", 7 * 60)
    queue.schedule("teen1", 6 * 60 + 30)
    queue.schedule("child1", 8 * 60)

    simulate_day(queue)
    check_limits(queue)

    print("\n--- Search: adult1 readings from 06:00 to 13:00 ---")
    for time, level in queue.find_readings("adult1", 6 * 60, 13 * 60):
        print(f"{clock(time)}  {level} mg/dL")

    queue.schedule("adult1", 9 * 60)
    queue.schedule("teen1", 8 * 60)
    queue.schedule("child1", 10 * 60)
    queue.cancel("teen1")
    queue.remove_patient("child1")
    print("\n--- Schedule after cancelling teen1 and removing child1 ---")
    for due, patient_id in queue.full_schedule():
        print(f"{clock(due)}  {patient_id}")

    compare_speed()


if __name__ == "__main__":
    main()
