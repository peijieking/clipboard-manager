import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

print(f'tk.VERTICAL = {tk.VERTICAL}')
print(f'VERTICAL from ttkbootstrap = {VERTICAL}')
print(f'ttk has VERTICAL? {hasattr(ttk, "VERTICAL")}')
print(f'ttk has Panedwindow? {hasattr(ttk, "Panedwindow")}')
print(f'ttk has PanedWindow? {hasattr(ttk, "PanedWindow")}')

# Test creating Panedwindow
app = ttk.Window()
try:
    pw = ttk.Panedwindow(app, orient=VERTICAL)
    print("Panedwindow created successfully with VERTICAL from constants")
except Exception as e:
    print(f"Error with VERTICAL from constants: {e}")

try:
    pw2 = ttk.Panedwindow(app, orient=tk.VERTICAL)
    print("Panedwindow created successfully with tk.VERTICAL")
except Exception as e:
    print(f"Error with tk.VERTICAL: {e}")

app.destroy()