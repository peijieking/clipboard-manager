"""Test the REAL scenario: user presses Ctrl+V, we suppress and resend"""
import keyboard
import time
import threading
import ctypes

keyboard.unhook_all()
time.sleep(0.1)
keyboard._listener.start_if_necessary()

print("=== Test: The REAL scenario we care about ===\n")

# What actually happens when we process Ctrl+V:
# 1. User presses Ctrl+V
# 2. Our hook sees Ctrl+V and returns False (suppress)
# 3. We advance to next history item and copy to clipboard
# 4. We send 'v' (since user is holding Ctrl)
# 5. PROBLEM: Does our hook see this simulated 'v' as user input?

events_from_hook = []
simulation_active = False

def debug_hook(event):
    global simulation_active
    
    # Check if this might be a simulated key
    is_replay = keyboard._listener.is_replaying
    
    if event.name in ['ctrl', 'left ctrl', 'right ctrl', 'v']:
        status = "SIMULATION" if simulation_active else "USER"
        events_from_hook.append((time.time(), event.name, event.event_type, is_replay, simulation_active))
        print(f"  [{status}] {event.name} {event.event_type} - is_replaying={is_replay}")
    
    return True

keyboard.hook(debug_hook, suppress=True)
time.sleep(0.1)

# Now let's simulate what happens when WE receive a Ctrl+V
print("="*60)
print("Test: Simulating Ctrl+V handling")
print("="*60)

# Simulate what happens when we WANT to send a V key (because user holds Ctrl)
# This is EXACTLY what our code does

print("\n--- Test 1: What keyboard library does ---")
events_from_hook.clear()

print("\nCalling keyboard.send('v')...")
start_time = time.time()
keyboard.send('v')
print(f"send() returned after {(time.time()-start_time)*1000:.2f}ms")

time.sleep(0.1)
print(f"\nEvents caught: {len(events_from_hook)}")

# Let's check what keyboard library uses internally for is_replaying
print("\n" + "="*60)
print("Checking keyboard library's internal handling")
print("="*60)

# Let's look at the actual listener code
import inspect
print("\nLooking at _listener class...")

# Check what happens when we use press_and_release
print("\n--- Test 2: What keyboard.press_and_release does ---")
events_from_hook.clear()

print("\nCalling keyboard.press_and_release('v')...")
start_time = time.time()
keyboard.press_and_release('v')
print(f"press_and_release() returned after {(time.time()-start_time)*1000:.2f}ms")

time.sleep(0.1)
print(f"\nEvents caught: {len(events_from_hook)}")

# The REAL test - let's simulate our actual flow
print("\n" + "="*60)
print("Test 3: OUR ACTUAL SCENARIO - suppressing and re-sending")
print("="*60)

keyboard.unhook_all()
time.sleep(0.1)

v_presses = []
processing = False

def our_actual_hook(event):
    global processing
    
    if event.name == 'v' and event.event_type == 'down':
        if keyboard._listener.is_replaying:
            print(f"  ✓ SKIPPING SIMULATED V - is_replaying=True")
            return True
        
        if processing:
            print(f"  !!! CAUGHT OUR OWN SIMULATION - THIS IS THE BUG!!!")
            return False
        
        # This is what we do: suppress and re-send
        print(f"  Got V down - SUPPRESSING and will resend...")
        processing = True
        
        def resend():
            global processing
            print(f"    Resending V... is_replaying={keyboard._listener.is_replaying}")
            
            # What keyboard.send does
            keyboard._listener.is_replaying = True
            print(f"    Set is_replaying=True: {keyboard._listener.is_replaying}")
            
            # Send the key
            keyboard.press_and_release('v')
            
            # Immediate reset (the bug!)
            keyboard._listener.is_replaying = False
            print(f"    Set is_replaying=False: {keyboard._listener.is_replaying}")
            
            time.sleep(0.05)
            processing = False
            print(f"    Done resending")
        
        threading.Thread(target=resend, daemon=True).start()
        return False  # Suppress
    
    return True

keyboard.hook(our_actual_hook, suppress=True)
print("\nHook installed. Now let's send a simulated V (as if user pressed it)...")
time.sleep(0.2)

# Simulate a user pressing V (this would be caught by our hook)
processing = False
events_from_hook.clear()

# Use Windows API to send a key (simulating user input)
ctypes.windll.user32.keybd_event(0x56, 0, 0, 0)  # V down
ctypes.windll.user32.keybd_event(0x56, 0, 2, 0)  # V up

time.sleep(0.3)

print("\n" + "="*60)
print("Test 4: WITH DELAYED RESET")
print("="*60)

keyboard.unhook_all()
time.sleep(0.1)

processing = False

def our_fixed_hook(event):
    global processing
    
    if event.name == 'v' and event.event_type == 'down':
        if keyboard._listener.is_replaying:
            print(f"  ✓ SKIPPING SIMULATED V - is_replaying=True")
            return True
        
        if processing:
            print(f"  !!! CAUGHT OUR OWN SIMULATION - STILL A BUG!!!")
            return False
        
        print(f"  Got V down - SUPPRESSING and will resend with delay...")
        processing = True
        
        def resend_fixed():
            global processing
            print(f"    Resending V... is_replaying={keyboard._listener.is_replaying}")
            
            keyboard._listener.is_replaying = True
            print(f"    Set is_replaying=True: {keyboard._listener.is_replaying}")
            
            keyboard.press_and_release('v')
            
            # DELAYED reset - THE FIX!
            def delayed_reset():
                time.sleep(0.1)
                keyboard._listener.is_replaying = False
                print(f"    Set is_replaying=False (delayed): {keyboard._listener.is_replaying}")
                processing = False
            
            threading.Thread(target=delayed_reset, daemon=True).start()
        
        threading.Thread(target=resend_fixed, daemon=True).start()
        return False  # Suppress
    
    return True

keyboard.hook(our_fixed_hook, suppress=True)
time.sleep(0.2)

processing = False
ctypes.windll.user32.keybd_event(0x56, 0, 0, 0)  # V down
ctypes.windll.user32.keybd_event(0x56, 0, 2, 0)  # V up

time.sleep(0.3)

# Cleanup
keyboard.unhook_all()

print("\n" + "="*60)
print("FINAL VERIFICATION - Check LLKHF_INJECTED flag")
print("="*60)

# Let's check if we can detect injected keys at Windows level
user32 = ctypes.WinDLL('user32', use_last_error=True)
HC_ACTION = 0
LLKHF_INJECTED = 0x00000010
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101

class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = (
        ('vkCode', ctypes.wintypes.DWORD),
        ('scanCode', ctypes.wintypes.DWORD),
        ('flags', ctypes.wintypes.DWORD),
        ('time', ctypes.wintypes.DWORD),
        ('dwExtraInfo', ctypes.POINTER(ctypes.c_ulong)),
    )

LowLevelKeyboardProc = ctypes.WINFUNCTYPE(
    ctypes.c_long,
    ctypes.c_int,
    ctypes.wintypes.WPARAM,
    ctypes.POINTER(KBDLLHOOKSTRUCT),
)

injected_events = []

def ll_hook_proc(nCode, wParam, lParam):
    if nCode == HC_ACTION and lParam.contents.vkCode == 0x56:  # V key
        kb = lParam.contents
        is_injected = (kb.flags & LLKHF_INJECTED) != 0
        event_type = "DOWN" if wParam == WM_KEYDOWN else "UP" if wParam == WM_KEYUP else str(wParam)
        injected_events.append((event_type, is_injected, kb.flags))
        print(f"  LL HOOK: V {event_type}, injected={is_injected}, flags=0x{kb.flags:08X}")
    return user32.CallNextHookEx(None, nCode, wParam, lParam)

hHook = user32.SetWindowsHookExW(13, LowLevelKeyboardProc(ll_hook_proc), None, 0)

print("\nSending simulated V key...")
injected_events.clear()
ctypes.windll.user32.keybd_event(0x56, 0, 0, 0)  # V down
ctypes.windll.user32.keybd_event(0x56, 0, 2, 0)  # V up
time.sleep(0.1)

print("\nSending via keyboard.send...")
keyboard.send('v')
time.sleep(0.1)

user32.UnhookWindowsHookEx(hHook)

print("\n" + "="*60)
print("SUMMARY OF FINDINGS")
print("="*60)
print("""
1. keyboard.send() sets is_replaying=True before sending keys
2. BUT it sets is_replaying=False IMMEDIATELY after sending
3. Windows hooks are ASYNCHRONOUS - callbacks come later
4. When callback arrives, is_replaying is already False!
5. Simulated keys HAVE LLKHF_INJECTED flag set - we could use this!
""")
