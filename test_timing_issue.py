import keyboard
import time
import threading

print("Testing the TIMING issue with is_replaying!")
print("=" * 80)

# 关键问题验证：
# 当 send() 函数设置 is_replaying=True -> 发送按键 -> 设置 is_replaying=False
# 但Windows钩子回调是异步的！可能在 is_replaying=False 之后才收到事件！

event_timestamps = []
send_timestamps = []

def track_send_timestamps(func):
    def wrapper(*args, **kwargs):
        start = time.time()
        send_timestamps.append(('start', start))
        result = func(*args, **kwargs)
        end = time.time()
        send_timestamps.append(('end', end))
        print(f"    [SEND] took {(end-start)*1000:.2f}ms")
        return result
    return wrapper

original_send = keyboard.send
keyboard.send = track_send_timestamps(original_send)
keyboard.press_and_release = track_send_timestamps(original_send)

ctrl_held = False
processing = False

def hook_callback(event):
    global ctrl_held, processing
    
    event_time = time.time()
    ir = keyboard._listener.is_replaying
    
    # 记录所有事件
    event_timestamps.append((event_time, event.name, event.event_type, ir))
    
    # 检查时序
    if send_timestamps:
        last_send_end = send_timestamps[-1][1] if send_timestamps[-1][0] == 'end' else None
        if last_send_end and event_time > last_send_end:
            delay = (event_time - last_send_end) * 1000
            if not ir:
                print(f"\n!!! CRITICAL ISSUE: Event arrived {delay:.2f}ms AFTER send() ended but is_replaying=False!")
                print(f"    Event: {event.name} {event.event_type}")
                print(f"    Send ended at: {last_send_end:.6f}")
                print(f"    Event arrived at: {event_time:.6f}")
    
    if ir:
        print(f"[HOOK] {event.name} {event.event_type} at {event_time:.6f} -> SIMULATED (ir=True)")
        return True
    
    # Track Ctrl
    if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
        if event.event_type == 'down':
            ctrl_held = True
        else:
            ctrl_held = False
        return True
    
    # Handle V
    if event.name == 'v' and event.event_type == 'down' and ctrl_held and not processing:
        processing = True
        print(f"\n[HOOK] Ctrl+V DETECTED at {event_time:.6f}")
        
        def do_paste():
            global processing
            print(f"  [THREAD] About to send Ctrl+V...")
            
            # 关键：is_replaying 只在 send() 期间为 True
            # 但事件可能在 send() 返回后才到达！
            print(f"  [THREAD] is_replaying before send: {keyboard._listener.is_replaying}")
            
            keyboard._listener.is_replaying = True
            print(f"  [THREAD] Manually set is_replaying=True")
            
            keyboard.press_and_release('ctrl+v')
            
            # 等待更长时间再设置回 False
            # time.sleep(0.05)  # 等待钩子处理完所有事件
            
            print(f"  [THREAD] is_replaying after send: {keyboard._listener.is_replaying}")
            
            # 不要立即设置为 False！让钩子有时间处理事件
            def reset_is_replaying():
                time.sleep(0.1)
                keyboard._listener.is_replaying = False
                print(f"  [THREAD] is_replaying reset to False after delay")
                processing = False
            
            threading.Thread(target=reset_is_replaying, daemon=True).start()
        
        threading.Thread(target=do_paste, daemon=True).start()
        return False  # 抑制原按键
    
    return True

# 查看 direct_callback 的实际调用
original_direct = keyboard._listener.direct_callback

def debug_direct(event):
    event_time = time.time()
    ir = keyboard._listener.is_replaying
    
    # 检查 send() 是否刚刚结束
    if send_timestamps and send_timestamps[-1][0] == 'end':
        time_since_send_end = (event_time - send_timestamps[-1][1]) * 1000
        if 0 < time_since_send_end < 100:  # 100ms 内
            print(f"[DIRECT] {event.name} {event.event_type} at {event_time:.6f}, ir={ir}, {(time_since_send_end):.2f}ms after send")
    
    return original_direct(event)

keyboard._listener.direct_callback = debug_direct

hook = keyboard.hook(hook_callback, suppress=True)
print("Hook installed!")
print("Press Ctrl+V in Notepad to test the timing issue!")
print("Press ESC to exit...\n")

try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook)
    keyboard._listener.direct_callback = original_direct
    
    print("\n\n" + "="*80)
    print("TIMELINE ANALYSIS:")
    print("="*80)
    
    print("\nSend timestamps:")
    for t, ts in send_timestamps:
        print(f"  {t}: {ts:.6f}")
    
    print("\nAll events:")
    for et, name, typ, ir in event_timestamps:
        # 计算与最近 send end 的距离
        rel = ""
        for st, sts in reversed(send_timestamps):
            if st == 'end':
                rel = f" ({(et-sts)*1000:+.2f}ms after send end)"
                break
        print(f"  {et:.6f}: {name} {typ}, ir={ir}{rel}")
    
    print("\nDone!")
