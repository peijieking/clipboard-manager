import keyboard
import time
import threading

print("Testing keyboard hook with GUI...")

import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

def test_hook():
    def on_key(event):
        print(f"Key: {event.name} {event.event_type}")
        return True
    
    try:
        keyboard.hook(on_key, suppress=True)
        print("Hook installed successfully")
        return True
    except Exception as e:
        print(f"Hook error: {e}")
        import traceback
        traceback.print_exc()
        return False

app = ttk.Window(themename="darkly")
app.title("Test")
app.geometry("400x300")

label = ttk.Label(app, text="Testing keyboard hook")
label.pack(pady=20)

status_label = ttk.Label(app, text="Installing hook...")
status_label.pack(pady=10)

def install_hook():
    result = test_hook()
    if result:
        status_label.config(text="Hook installed successfully")
    else:
        status_label.config(text="Hook installation failed!")

threading.Thread(target=install_hook, daemon=True).start()

def close():
    print("Closing...")
    try:
        keyboard.unhook_all()
    except:
        pass
    app.quit()
    app.destroy()

app.after(3000, close)

print("Starting mainloop...")
try:
    app.mainloop()
except Exception as e:
    print(f"Mainloop error: {e}")
    import traceback
    traceback.print_exc()

print("Done")
