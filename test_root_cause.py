import keyboard
import time
import threading

# 记录事件顺序
events = []
original_direct_callback = keyboard._listener.direct_callback

def patched_direct_callback(event):
    """Patch direct_callback to log when it's called"""
    result = original_direct_callback(event)
    events.append((time.time(), 'direct_callback', event.name, event.event_type, 
                   keyboard._listener.is_replaying, result))
    return result

keyboard._listener.direct_callback = patched_direct_callback

def our_hook(event):
    events.append((time.time(), 'our_hook', event.name, event.event_type, 
                   keyboard._listener.is_replaying, None))
    
    if event.name == 'f11' and event.event_type == 'down':
        print("\n=== 触发测试 ===")
        
        def test_send():
            t1 = time.time()
            events.append((t1, 'send_start', 'a', 'press', None, None))
            
            # 手动执行 send 的逻辑
            keyboard._listener.is_replaying = True
            events.append((time.time(), 'set_ir_true', 'a', None, True, None))
            
            parsed = keyboard.parse_hotkey('a')
            for step in parsed:
                for scan_codes in step:
                    keyboard._os_keyboard.press(scan_codes[0])
                    events.append((time.time(), 'after_press', 'a', 'press', 
                                   keyboard._listener.is_replaying, None))
                for scan_codes in reversed(step):
                    keyboard._os_keyboard.release(scan_codes[0])
                    events.append((time.time(), 'after_release', 'a', 'release', 
                                   keyboard._listener.is_replaying, None))
            
            # send 立即设置为 False
            keyboard._listener.is_replaying = False
            events.append((time.time(), 'set_ir_false', 'a', None, False, None))
            
            print(f"send 执行完毕，耗时: {(time.time() - t1)*1000:.3f}ms")
            
            # 等待一下看看钩子什么时候收到
            time.sleep(0.1)
            print_events()
        
        threading.Thread(target=test_send, daemon=True).start()
        return False
    
    return True

def print_events():
    print("\n=== 事件时间线 ===")
    sorted_events = sorted(events, key=lambda x: x[0])
    start_time = sorted_events[0][0] if sorted_events else 0
    for e in sorted_events:
        rel_time = (e[0] - start_time) * 1000
        print(f"{rel_time:6.2f}ms | {e[1]:20} | key={e[2]:5} | type={str(e[3]):10} | ir={str(e[4]):5} | result={e[5]}")

keyboard.hook(our_hook, suppress=True)
print("按 F11 开始测试，按 Ctrl+C 退出")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print_events()
    print("退出")
