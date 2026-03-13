import sys
import traceback
import threading

print("Starting debug script...")
print(f"Python version: {sys.version}")

try:
    import tkinter as tk
    print("tkinter imported")
    
    import ttkbootstrap as ttk
    from ttkbootstrap.constants import *
    print("ttkbootstrap imported")
    
    import keyboard
    print("keyboard imported")
    
    import pyperclip
    print("pyperclip imported")
    
except Exception as e:
    print(f"Import error: {e}")
    traceback.print_exc()
    sys.exit(1)

def test_gui():
    try:
        print("Creating test window...")
        app = ttk.Window(themename="darkly")
        app.title("Test")
        app.geometry("400x300")
        
        label = ttk.Label(app, text="Test Window")
        label.pack(pady=20)
        
        print("Window created, setting up after callback...")
        
        def close_after():
            print("Closing test window...")
            app.quit()
            app.destroy()
        
        app.after(2000, close_after)
        
        print("Starting mainloop...")
        app.mainloop()
        print("Mainloop exited normally")
        
    except Exception as e:
        print(f"GUI error: {e}")
        traceback.print_exc()

def test_keyboard_hook():
    try:
        print("Testing keyboard hook...")
        
        def hook_callback(event):
            print(f"Hook event: {event.name} {event.event_type}")
            return True
        
        # keyboard.hook(hook_callback, suppress=True)
        print("Hook test - not installing actual hook")
        
    except Exception as e:
        print(f"Hook error: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    test_gui()
    test_keyboard_hook()
    print("All tests done!")
