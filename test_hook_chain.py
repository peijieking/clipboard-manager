"""
Test the hook chain processing order

CRITICAL DISCOVERY:
In direct_callback:

    if self.is_replaying:
        return True  # Line 233
    
    if not all(hook(event) for hook in self.blocking_hooks):
        return False  # Line 236-237

This means:
1. is_replaying check happens BEFORE ANY blocking hook is called
2. If is_replaying is True, ALL hooks are skipped and event passes through

BUT the problem is:
- send() sets is_replaying=True, sends keys, sets is_replaying=False
- But Windows hook events arrive ASYNCHRONOUSLY
- When event arrives, send() has ALREADY set is_replaying=False!

So our hook sees the simulated key as if it was user input!
"""
import keyboard
import time
import threading

# ==============================================
# Patch to understand the flow
# ==============================================
original_direct = keyboard._listener.direct_callback
original_send = keyboard.send

event_timeline = []

def patched_direct(event):
    t = time.time()
    ir = keyboard._listener.is_replaying
    event_timeline.append(('direct', t, ir, event))
    
    # Check if this is our simulated key by checking the hook chain
    result = original_direct(event)
    event_timeline.append(('direct_result', t, ir, result))
    return result

keyboard._listener.direct_callback = patched_direct

# Track send calls
def traced_send(hotkey, *args, **kwargs):
    t = time.time()
    event_timeline.append(('send_start', t, keyboard._listener.is_replaying, hotkey))
    
    keyboard._listener.is_replaying = True
    event_timeline.append(('send_set_ir_true', time.time(), True, hotkey))
    
    # Send keys using low-level
    parsed = keyboard.parse_hotkey(hotkey)
    for step in parsed:
        for sc in step:
            keyboard._winkeyboard.press(sc[0])
        for sc in reversed(step):
            keyboard._winkeyboard.release(sc[0])
    
    t2 = time.time()
    event_timeline.append(('send_done', t2, keyboard._listener.is_replaying, hotkey))
    
    # If we reset here, it's TOO EARLY!
    # keyboard._listener.is_replaying = False
    
    # Instead, delay the reset
    def delayed_reset():
        time.sleep(0.1)
        keyboard._listener.is_replaying = False
        event_timeline.append(('send_reset_ir', time.time(), False, hotkey))
    
    threading.Thread(target=delayed_reset, daemon=True).start()

# ==============================================
# Test hooks
# ==============================================
_ctrl_held = False

def hook1(event):
    t = time.time()
    ir = keyboard._listener.is_replaying
    event_timeline.append(('hook1', t, ir, event))
    
    global _ctrl_held
    if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
        _ctrl_held = (event.event_type == 'down')
        return True
    
    if event.name == 'v' and event.event_type == 'down' and _ctrl_held:
        print(f"\n[Ctrl+V] detected! Simulating paste...")
        traced_send('v')
        return False  # Suppress
    
    return True

def hook2(event):
    t = time.time()
    ir = keyboard._listener.is_replaying
    event_timeline.append(('hook2', t, ir, event))
    return True

# ==============================================
# Run test
# ==============================================
keyboard.hook(hook1, suppress=True)
keyboard.hook(hook2, suppress=True)

print("="*60)
print("Hook Chain Test")
print("="*60)
print("Press Ctrl+V to test")
print("Press ESC to show timeline")
print("="*60)

keyboard.wait('esc')

# Print timeline
print("\n" + "="*80)
print("TIMELINE (earliest first):")
print("="*80)

start_t = event_timeline[0][1] if event_timeline else 0
for item in sorted(event_timeline, key=lambda x: x[1]):
    typ, t, ir, data = item
    rel_t = (t - start_t) * 1000
    print(f"  {rel_t:6.2f}ms | {typ:20} | is_replaying={ir!r:5} | {data}")
