import keyboard
import time
import threading

def on_key_event(event):
    if event.event_type == 'down':
        print(f"Key down: {event.name}")
    elif event.event_type == 'up':
        print(f"Key up: {event.name}")

print("Testing keyboard hook...")
print("Press some keys, press ESC to exit")

hook = keyboard.hook(on_key_event)

try:
    keyboard.wait('esc')
except KeyboardInterrupt:
    pass
finally:
    keyboard.unhook(hook)
    print("Done")
