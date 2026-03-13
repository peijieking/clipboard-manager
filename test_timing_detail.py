import keyboard
import time
import threading

event_timestamps = []
is_replaying_override = False
replay_lock = threading.Lock()

def log_event(source, event, extra=""):
    timestamp = time.time()
    msg = f"[{timestamp:.6f}] {source}: {event.name} {event.event_type} is_replaying={keyboard._listener.is_replaying} override={is_replaying_override} {extra}"
    print(msg)
    event_timestamps.append((timestamp, source, event.name, event.event_type, 
                            keyboard._listener.is_replaying, is_replaying_override))

def test_hook(event):
    global is_replaying_override
    
    if keyboard._listener.is_replaying or is_replaying_override:
        log_event("HOOK-PASS", event)
        return True
    
    log_event("HOOK-CAPTURE", event)
    
    if event.name == 'f12' and event.event_type == 'down':
        print("\n=== 开始测试 ===")
        
        def do_simulate():
            global is_replaying_override
            
            sim_start = time.time()
            print(f"[{sim_start:.6f}] SIM: 开始模拟 'a' 键")
            
            with replay_lock:
                is_replaying_override = True
                keyboard._listener.is_replaying = True
            
            print(f"[{time.time():.6f}] SIM: 设置标志后 is_replaying={keyboard._listener.is_replaying} override={is_replaying_override}")
            
            # 直接调用底层发送函数
            from keyboard._winkeyboard import press, release
            scan_code = list(keyboard._winkeyboard.from_name['a'])[0][0]
            print(f"[{time.time():.6f}] SIM: 发送 press('a') scan_code={scan_code}")
            press(scan_code)
            print(f"[{time.time():.6f}] SIM: press 完成")
            time.sleep(0.001)
            print(f"[{time.time():.6f}] SIM: 发送 release('a')")
            release(scan_code)
            print(f"[{time.time():.6f}] SIM: release 完成")
            
            # 检查send函数的行为
            print(f"[{time.time():.6f}] SIM: send() 执行后 is_replaying={keyboard._listener.is_replaying}")
            
            def reset_flags():
                global is_replaying_override
                time.sleep(0.05)  # 给钩子足够时间处理
                with replay_lock:
                    is_replaying_override = False
                    keyboard._listener.is_replaying = False
                print(f"[{time.time():.6f}] SIM: 重置标志后 is_replaying={keyboard._listener.is_replaying}")
            
            threading.Thread(target=reset_flags, daemon=True).start()
        
        threading.Thread(target=do_simulate, daemon=True).start()
        return False
    
    return True

keyboard.hook(test_hook, suppress=True)
print("测试脚本启动，按 F12 测试，按 Ctrl+C 退出")

try:
    while True:
        time.sleep(0.1)
except KeyboardInterrupt:
    print("\n=== 事件时间线 ===")
    for t in sorted(event_timestamps, key=lambda x: x[0]):
        print(f"[{t[0]:.6f}] {t[1]}: {t[2]} {t[3]} ir={t[4]} override={t[5]}")
    print("退出")
