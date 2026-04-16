import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import pyperclip
import time
import threading
import re
import os
from datetime import datetime

history = []
MAX_HISTORY = 100
_clearing = False
_copying_back = False
current_index = 0
auto_advance_enabled = False
last_clipboard_change_time = 0
_auto_advancing = False
_last_auto_advance_text = ""
_paste_sequence_started = False
search_results = []
is_searching = False

HISTORY_FILE = "clipboard_history.md"

def save_history_to_file():
    global history
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            f.write("# Clipboard History\n\n")
            f.write(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("---\n\n")
            
            if not history:
                f.write("*No clipboard history yet.*\n")
                return
            
            for i, item in enumerate(reversed(history), 1):
                f.write(f"## Item {i}\n\n")
                f.write(f"**Time:** {item['time']}\n\n")
                f.write(f"**Content:**\n\n")
                f.write("```\n")
                f.write(item['content'] + "\n")
                f.write("```\n\n")
                f.write("---\n\n")
    except Exception as e:
        print(f"Error saving history to file: {e}")

def load_history_from_file():
    global history
    if not os.path.exists(HISTORY_FILE):
        return []
    
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
        
        items = re.findall(r'## Item \d+\n\n\*\*Time:\*\* (.+?)\n\n\*\*Content:\*\*\n\n```\n(.*?)\n```', content, re.DOTALL)
        
        loaded_history = []
        for time_str, content_str in items:
            loaded_history.append({
                'content': content_str,
                'time': time_str
            })
        
        return list(reversed(loaded_history))
    except Exception as e:
        print(f"Error loading history from file: {e}")
        return []

def add_to_history(text):
    global history, last_clipboard_change_time
    
    for i, item in enumerate(history):
        if item['content'] == text:
            existing_item = history.pop(i)
            history.append(existing_item)
            last_clipboard_change_time = time.time()
            save_history_to_file()
            return
    
    history.append({
        'content': text,
        'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })
    
    last_clipboard_change_time = time.time()
    
    while len(history) > MAX_HISTORY:
        history.pop(0)
    
    save_history_to_file()

def monitor_clipboard(treeview, detail_text):
    global _clearing, _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _last_auto_advance_text, _paste_sequence_started

    while True:
        try:
            text = pyperclip.paste()
            current_time = time.time()
            
            if text and text.strip() and not _clearing and not _copying_back and not _auto_advancing:
                
                if text == _last_auto_advance_text and current_time - last_clipboard_change_time < 3.0:
                    print(f"Ignoring auto-advance echo: {text[:30]}...")
                    continue
                
                if (auto_advance_enabled and 
                    any(item['content'] == text for item in history) and 
                    current_time - last_clipboard_change_time < 2.0):
                    continue
                
                add_to_history(text)
                
                current_index = 0
                _paste_sequence_started = False
                
                _last_auto_advance_text = ""
                
                treeview.after(0, lambda: refresh_treeview(treeview))
                
        except Exception as e:
            print(f"Clipboard error: {e}")
        time.sleep(0.5)

def monitor_paste_events():
    global auto_advance_enabled
    
    def on_paste():
        if auto_advance_enabled and history:
            advance_to_next_item()
            return
    
    try:
        import keyboard
        keyboard.add_hotkey("ctrl+v", on_paste, suppress=False)
        print("Paste monitoring enabled - Ctrl+V will auto-advance!")
        return True
    except Exception as e:
        print(f"Could not monitor paste events: {e}")
        return False

def advance_to_next_item():
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _last_auto_advance_text, _paste_sequence_started
    
    if not history or not auto_advance_enabled:
        return
    
    items_list = history
    if len(items_list) == 0:
        return
    
    if not _paste_sequence_started:
        current_index = 0
        _paste_sequence_started = True
    else:
        current_index = (current_index + 1) % len(items_list)
    
    _auto_advancing = True
    _copying_back = True
    
    current_text = items_list[current_index]['content']
    
    last_clipboard_change_time = time.time()
    _last_auto_advance_text = current_text
    pyperclip.copy(current_text)
    
    def re_enable():
        global _copying_back, _auto_advancing
        time.sleep(1.2)
        _copying_back = False
        _auto_advancing = False
    
    threading.Thread(target=re_enable, daemon=True).start()

def refresh_treeview(treeview):
    global history, is_searching, search_results
    
    for item in treeview.get_children():
        treeview.delete(item)
    
    display_list = search_results if is_searching else history
    
    if not display_list:
        return
    
    for i, item in enumerate(reversed(display_list), 1):
        display_content = item['content'][:50] + ("..." if len(item['content']) > 50 else "")
        
        treeview.insert('', 'end', values=(i, display_content, item['time']))

def show_detail(event, treeview, detail_text):
    selection = treeview.selection()
    if not selection:
        return
    
    item = selection[0]
    values = treeview.item(item, 'values')
    if not values:
        return
    
    display_index = int(values[0])
    display_list = search_results if is_searching else history
    
    if is_searching:
        reversed_list = list(reversed(search_results))
        actual_index = display_index - 1
        if 0 <= actual_index < len(reversed_list):
            selected_item = reversed_list[actual_index]
            content = selected_item['content']
            time_str = selected_item['time']
        else:
            return
    else:
        reversed_list = list(reversed(history))
        actual_index = display_index - 1
        if 0 <= actual_index < len(reversed_list):
            selected_item = reversed_list[actual_index]
            content = selected_item['content']
            time_str = selected_item['time']
        else:
            return
    
    detail_text.config(state=tk.NORMAL)
    detail_text.delete(1.0, tk.END)
    detail_text.insert(tk.END, f"=== 详细信息 ===\n\n")
    detail_text.insert(tk.END, f"序号: {display_index}\n")
    detail_text.insert(tk.END, f"时间: {time_str}\n")
    detail_text.insert(tk.END, f"内容长度: {len(content)} 字符\n\n")
    detail_text.insert(tk.END, f"=== 完整内容 ===\n\n")
    detail_text.insert(tk.END, content)
    detail_text.config(state=tk.DISABLED)

def perform_search(treeview, search_var, regex_var):
    global is_searching, search_results
    
    search_text = search_var.get().strip()
    use_regex = regex_var.get()
    
    if not search_text:
        is_searching = False
        search_results = []
        refresh_treeview(treeview)
        return
    
    is_searching = True
    search_results = []
    
    for item in history:
        content = item['content']
        try:
            if use_regex:
                if re.search(search_text, content, re.IGNORECASE):
                    search_results.append(item)
            else:
                if search_text.lower() in content.lower():
                    search_results.append(item)
        except re.error:
            pass
    
    refresh_treeview(treeview)

def toggle_auto_advance():
    global auto_advance_enabled, _paste_sequence_started
    auto_advance_enabled = not auto_advance_enabled
    _paste_sequence_started = False
    
    if auto_advance_enabled:
        print("Auto-advance enabled! Each Ctrl+V will move to the next item automatically!")
    else:
        print("Auto-advance disabled - normal clipboard behavior")
    
    return auto_advance_enabled

def reset_to_newest(treeview):
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started
    if history:
        current_index = len(history) - 1
        _paste_sequence_started = False
        newest_item = history[current_index]['content']
        
        _copying_back = True
        _auto_advancing = True
        last_clipboard_change_time = time.time()
        pyperclip.copy(newest_item)
        
        print(f"Reset to newest: {newest_item[:50]}")
        
        def re_enable():
            global _copying_back, _auto_advancing
            time.sleep(1.0)
            _copying_back = False
            _auto_advancing = False
        
        threading.Thread(target=re_enable, daemon=True).start()

def reset_to_start_sequence(treeview):
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started
    if history:
        current_index = 0
        _paste_sequence_started = False
        oldest_item = history[current_index]['content']
        
        _copying_back = True
        _auto_advancing = True
        last_clipboard_change_time = time.time()
        pyperclip.copy(oldest_item)
        
        print(f"Reset to start of sequence: {oldest_item[:50]}")
        
        def re_enable():
            global _copying_back, _auto_advancing
            time.sleep(1.0)
            _copying_back = False
            _auto_advancing = False
        
        threading.Thread(target=re_enable, daemon=True).start()

def copy_selected(treeview):
    global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started
    
    try:
        selection = treeview.selection()
        if selection:
            item = selection[0]
            values = treeview.item(item, 'values')
            if not values:
                return
            
            display_index = int(values[0])
            display_list = search_results if is_searching else history
            
            reversed_list = list(reversed(display_list))
            actual_index = display_index - 1
            
            if 0 <= actual_index < len(reversed_list):
                selected_text = reversed_list[actual_index]['content']
                
                if not is_searching:
                    current_index = actual_index
                
                _paste_sequence_started = False
                
                _copying_back = True
                _auto_advancing = True
                last_clipboard_change_time = time.time()
                pyperclip.copy(selected_text)
                
                print(f"Copied: {selected_text[:50]}")
                
                def re_enable():
                    global _copying_back, _auto_advancing
                    time.sleep(1.0)
                    _copying_back = False
                    _auto_advancing = False
                
                threading.Thread(target=re_enable, daemon=True).start()
                
    except Exception as e:
        print(f"Copy failed: {e}")

def clear_history(treeview, detail_text):
    global history, _clearing, current_index, _paste_sequence_started, is_searching, search_results
    _clearing = True
    history.clear()
    current_index = 0
    _paste_sequence_started = False
    is_searching = False
    search_results = []
    pyperclip.copy("")
    
    for item in treeview.get_children():
        treeview.delete(item)
    
    detail_text.config(state=tk.NORMAL)
    detail_text.delete(1.0, tk.END)
    detail_text.config(state=tk.DISABLED)
    
    save_history_to_file()
    
    time.sleep(0.6)
    _clearing = False

def on_double_click(event, treeview):
    try:
        treeview.after(10, lambda: copy_selected(treeview))
    except Exception as e:
        print(f"Double-click failed: {e}")

def main():
    global history
    
    loaded_history = load_history_from_file()
    if loaded_history:
        history = loaded_history
        print(f"Loaded {len(history)} items from history file")
    
    root = ttkb.Window(themename="flatly")
    root.title("Clipboard History Manager")
    root.geometry("900x700")
    
    root.attributes('-topmost', True)
    root.attributes('-alpha', 0.98)

    main_frame = ttkb.Frame(root, padding=10)
    main_frame.pack(fill=BOTH, expand=YES)

    title_label = ttkb.Label(
        main_frame, 
        text="📋 Clipboard History Manager", 
        font=("Arial", 18, "bold"),
        bootstyle="primary"
    )
    title_label.pack(pady=(0, 10))

    status_frame = ttkb.Frame(main_frame)
    status_frame.pack(fill=X, pady=5)
    
    status_label = ttkb.Label(
        status_frame, 
        text="Auto-Advance: OFF", 
        font=("Arial", 11),
        bootstyle="danger"
    )
    status_label.pack(side=LEFT)
    
    history_count_label = ttkb.Label(
        status_frame,
        text=f"历史记录: {len(history)} 项",
        font=("Arial", 11),
        bootstyle="info"
    )
    history_count_label.pack(side=RIGHT)

    def update_status():
        global is_searching
        status_text = "Auto-Advance: ON" if auto_advance_enabled else "Auto-Advance: OFF"
        status_label.config(text=status_text, bootstyle="success" if auto_advance_enabled else "danger")
        
        display_count = len(search_results) if is_searching else len(history)
        if is_searching:
            history_count_label.config(text=f"搜索结果: {display_count} 项 (共 {len(history)} 项)", bootstyle="warning")
        else:
            history_count_label.config(text=f"历史记录: {display_count} 项", bootstyle="info")
        
        root.after(1000, update_status)
    
    update_status()

    search_frame = ttkb.LabelFrame(main_frame, text="🔍 搜索", padding=10)
    search_frame.pack(fill=X, pady=5)
    
    search_var = tk.StringVar()
    search_entry = ttkb.Entry(
        search_frame, 
        textvariable=search_var,
        font=("Arial", 11),
        width=50
    )
    search_entry.pack(side=LEFT, padx=5, fill=X, expand=YES)
    
    regex_var = tk.BooleanVar()
    regex_check = ttkb.Checkbutton(
        search_frame,
        text="正则表达式",
        variable=regex_var,
        bootstyle="primary-round-toggle"
    )
    regex_check.pack(side=LEFT, padx=5)
    
    search_btn = ttkb.Button(
        search_frame,
        text="搜索",
        command=lambda: perform_search(treeview, search_var, regex_var),
        bootstyle="primary"
    )
    search_btn.pack(side=LEFT, padx=5)
    
    clear_search_btn = ttkb.Button(
        search_frame,
        text="清除搜索",
        command=lambda: [search_var.set(""), perform_search(treeview, search_var, regex_var)],
        bootstyle="secondary"
    )
    clear_search_btn.pack(side=LEFT, padx=5)

    paned_window = ttkb.PanedWindow(main_frame, orient=VERTICAL)
    paned_window.pack(fill=BOTH, expand=YES, pady=10)

    tree_frame = ttkb.LabelFrame(paned_window, text="📋 剪贴板历史", padding=5)
    paned_window.add(tree_frame, weight=3)

    columns = ("序号", "内容", "时间")
    treeview = ttkb.Treeview(
        tree_frame,
        columns=columns,
        show="headings",
        bootstyle="primary",
        height=10
    )
    
    treeview.heading("序号", text="序号", anchor=CENTER)
    treeview.heading("内容", text="内容", anchor=W)
    treeview.heading("时间", text="时间", anchor=CENTER)
    
    treeview.column("序号", width=50, anchor=CENTER)
    treeview.column("内容", width=500, anchor=W)
    treeview.column("时间", width=150, anchor=CENTER)
    
    tree_scroll = ttkb.Scrollbar(tree_frame, orient=VERTICAL, command=treeview.yview)
    treeview.configure(yscrollcommand=tree_scroll.set)
    
    treeview.pack(side=LEFT, fill=BOTH, expand=YES)
    tree_scroll.pack(side=RIGHT, fill=Y)

    detail_frame = ttkb.LabelFrame(paned_window, text="📝 详细信息", padding=5)
    paned_window.add(detail_frame, weight=2)

    detail_text = ttkb.Text(
        detail_frame,
        font=("Consolas", 10),
        wrap=WORD,
        state=DISABLED,
        height=8
    )
    
    detail_scroll = ttkb.Scrollbar(detail_frame, orient=VERTICAL, command=detail_text.yview)
    detail_text.configure(yscrollcommand=detail_scroll.set)
    
    detail_text.pack(side=LEFT, fill=BOTH, expand=YES)
    detail_scroll.pack(side=RIGHT, fill=Y)

    treeview.bind('<<TreeviewSelect>>', lambda e: show_detail(e, treeview, detail_text))
    treeview.bind('<Double-1>', lambda e: on_double_click(e, treeview))
    search_entry.bind('<Return>', lambda e: perform_search(treeview, search_var, regex_var))

    control_frame = ttkb.LabelFrame(main_frame, text="🎮 控制", padding=10)
    control_frame.pack(fill=X, pady=5)

    def toggle_button():
        enabled = toggle_auto_advance()
        toggle_advance_btn.config(
            text="禁用自动前进" if enabled else "启用自动前进",
            bootstyle="success" if enabled else "danger"
        )
        refresh_treeview(treeview)

    toggle_advance_btn = ttkb.Button(
        control_frame,
        text="启用自动前进",
        command=toggle_button,
        bootstyle="danger"
    )
    toggle_advance_btn.pack(side=LEFT, padx=5)

    reset_btn = ttkb.Button(
        control_frame,
        text="重置到最新",
        command=lambda: [reset_to_newest(treeview), root.after(100, lambda: refresh_treeview(treeview))],
        bootstyle="info"
    )
    reset_btn.pack(side=LEFT, padx=5)

    reset_sequence_btn = ttkb.Button(
        control_frame,
        text="重置到开头",
        command=lambda: [reset_to_start_sequence(treeview), root.after(100, lambda: refresh_treeview(treeview))],
        bootstyle="info"
    )
    reset_sequence_btn.pack(side=LEFT, padx=5)

    btn_frame = ttkb.Frame(main_frame)
    btn_frame.pack(pady=5)

    copy_btn = ttkb.Button(
        btn_frame,
        text="复制选中项",
        command=lambda: [copy_selected(treeview), root.after(100, lambda: refresh_treeview(treeview))],
        bootstyle="primary"
    )
    copy_btn.pack(side=LEFT, padx=5)

    clear_btn = ttkb.Button(
        btn_frame,
        text="清空历史",
        command=lambda: clear_history(treeview, detail_text),
        bootstyle="danger"
    )
    clear_btn.pack(side=LEFT, padx=5)

    quit_btn = ttkb.Button(
        btn_frame,
        text="退出",
        command=root.destroy,
        bootstyle="secondary"
    )
    quit_btn.pack(side=LEFT, padx=5)

    instructions_frame = ttkb.LabelFrame(main_frame, text="📖 使用说明", padding=10)
    instructions_frame.pack(fill=X, pady=5)
    
    instructions = [
        "1. 复制内容将自动添加到历史记录",
        "2. 点击列表项查看详细信息",
        "3. 双击列表项复制到剪贴板",
        "4. 使用搜索框进行关键字或正则表达式搜索",
        "5. 历史记录自动保存到 clipboard_history.md 文件"
    ]
    
    for instruction in instructions:
        info_label = ttkb.Label(
            instructions_frame,
            text=instruction,
            font=("Arial", 9),
            bootstyle="secondary"
        )
        info_label.pack(anchor=W)

    refresh_treeview(treeview)

    threading.Thread(target=monitor_clipboard, args=(treeview, detail_text), daemon=True).start()
    
    paste_monitoring = monitor_paste_events()
    if not paste_monitoring:
        pass

    root.mainloop()

if __name__ == "__main__":
    main()
