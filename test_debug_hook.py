import keyboard
import time
import threading

is_replaying_override = False
replay_lock = threading.Lock()

def test_hook(event):
    global is_replaying_override
    
    # 检查是否是我们自己模拟的按键
    if keyboard._listener.is_replaying or is_replaying_override:
        print(f"[HOOK] 放行模拟按键: {event.name} {event.event_type} - is_replaying={keyboard._listener.is_replaying}, override={is_replaying_override}")
        return True
    
    print(f"[HOOK] 捕获按键: {event.name} {event.event_type}")
    
    if event.name == 'v' and event.event_type == 'down':
        # 检查Ctrl是否被按下
        if keyboard.is_pressed('ctrl'):
            print("[HOOK] 检测到 Ctrl+V!")
            
            def do_simulate():
                global is_replaying_override
                
                print("[SIM] 开始模拟V键")
                
                with replay_lock:
                    is_replaying_override = True
                    keyboard._listener.is_replaying = True
                
                try:
                    print(f"[SIM] 设置后 - is_replaying={keyboard._listener.is_replaying}, override={is_replaying_override}")
                    keyboard.press_and_release('v')
                    print(f"[SIM] 发送后立即 - is_replaying={keyboard._listener.is_replaying}, override={is_replaying_override}")
                finally:
                    def reset():
                        global is_replaying_override
                        time.sleep(0.1)
                        with replay_lock:
                            is_replaying_override = False
                            keyboard._listener.is_replaying = False
                        print(f"[SIM] 重置后 - is_replaying={keyboard._listener.is_replaying}, override={is_replaying_override}")
                    
                    threading.Thread(target=reset, daemon=True).start()
            
            threading.Thread(target=do_simulate, daemon=True).start()
            return False  # 抑制原始按键
    
    return True

keyboard.hook(test_hook, suppress=True)
print("测试脚本启动，按 Ctrl+C 退出")
print("按 Ctrl+V 测试钩子...")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("退出")
