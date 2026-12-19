# DoseQueue page: a window to type in. Class simulation, NOT for real medical use.
# It uses the same data structures and dose math as dosequeue.py.
import tkinter as tk
from tkinter import ttk

import dosequeue as dq

dq.load_data()
window = tk.Tk()
window.title("DoseQueue (class simulation)")
page = ttk.Frame(window, padding=15)
page.grid()

def field(row, label, value):
    ttk.Label(page, text=label).grid(row=row, column=0, sticky="w", pady=2)
    box = ttk.Entry(page, width=22)
    box.insert(0, value)
    box.grid(row=row, column=1, sticky="w")
    return box

def readings(node):  # in-order traversal of the tree
    if node:
        yield from readings(node[2])
        yield f"hour {node[0]:g}: {node[1]}"
        yield from readings(node[3])

def show_history(*_):
    history.delete(0, "end")
    patient = dq.patients.get(who.get())
    if patient:
        for line in readings(patient["log"]):
            history.insert("end", line)
        history.see("end")

def number(box, lowest, highest=100000):
    value = float(box.get())
    if not lowest <= value <= highest:
        raise ValueError
    return value

def get_dose():
    if who.get() not in dq.patients:
        result.config(text="Patient not found")
        return
    try:
        values = number(hour, 0, 24), number(glucose, 1), number(carbs, 0)
    except ValueError:
        result.config(text="Check the numbers")
        return
    dose, why = dq.record_dose(who.get(), *values)
    result.config(text=f"Give {dose} units ({why})")
    show_history()

def add_patient():
    pid = new_id.get().strip()
    try:
        if not pid:
            raise ValueError
        values = number(weight, 1), number(sensitivity, 0.1), number(ratio, 0.1)
    except ValueError:
        result.config(text="Check the new patient fields")
        return
    dq.patients[pid] = dq.new_patient(age.get(), *values)
    dq.cancel(pid)
    who.config(values=list(dq.patients))
    who.set(pid)
    show_history()
    result.config(text=f"Added {pid}")

ttk.Label(page, text="Patient").grid(row=0, column=0, sticky="w")
who = ttk.Combobox(page, values=list(dq.patients), width=19)
who.set("P1")
who.grid(row=0, column=1, sticky="w")
who.bind("<<ComboboxSelected>>", show_history)

hour = field(1, "Time (hour 0-24)", "8")
glucose = field(2, "Glucose (mg/dL)", "180")
carbs = field(3, "Food eaten (g of carbs)", "30")
ttk.Button(page, text="Get dose", command=get_dose).grid(row=4, column=1, sticky="w", pady=6)
result = ttk.Label(page, text="", font=("Segoe UI", 14, "bold"))
result.grid(row=5, column=0, columnspan=2, sticky="w")

ttk.Label(page, text="Past information").grid(row=6, column=0, sticky="w", pady=(10, 2))
history = tk.Listbox(page, width=52, height=8)
history.grid(row=7, column=0, columnspan=2, sticky="w")

ttk.Label(page, text="Add a new patient", font=("Segoe UI", 10, "bold")).grid(
    row=8, column=0, sticky="w", pady=(12, 2))
new_id = field(9, "ID", "maria")
age = field(10, "Age group", "adult")
weight = field(11, "Weight (kg)", "70")
sensitivity = field(12, "Sensitivity", "50")
ratio = field(13, "Carb ratio", "10")
ttk.Button(page, text="Add patient", command=add_patient).grid(row=14, column=1, sticky="w", pady=6)

if __name__ == "__main__":
    window.mainloop()
