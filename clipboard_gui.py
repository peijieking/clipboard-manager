import tkinter as tk
from tkinter import ttk, messagebox
import pyperclip
import time
import threading
from collections import OrderedDict
import keyboard
import re
import os
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *

history = OrderedDict()
MAX_HISTORY = 50
_clearing = False
_copying_back = False
current_index = 0
auto_advance_enabled = False
last_clipboard_change_time = 0
_auto_advancing = False
_last_auto_advance_text = ""
_paste_sequence_started = False
HISTORY_FILE = "clipboard_history.md"
_search_active = False
_current_search_text = ""
_current_use_regex = False

def load_history_from_file():
    """从文件加载剪贴板历史"""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                entries = content.split('---\n')
                for entry in entries:
                    if entry.strip():
                        lines = entry.strip().split('\n')
                        text = []
                        timestamp = None
                        for line in lines:
                            if line.startswith('时间: '):
                                timestamp = line[4:]
                            elif line.startswith('内容: '):
                                text.append(line[4:])
                            elif line.startswith('     '):
                                text.append(line[5:])
                        if text and timestamp:
                            full_text = '\n'.join(text)
                            if full_text and full_text not in history:
                                history[full_text] = timestamp
                                if len(history) > MAX_HISTORY:
                                    history.popitem(last=False)
        except Exception as e:
            print(f"加载历史失败: {e}")

def save_history_to_file():
    """保存剪贴板历史到文件"""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            for text, timestamp in history.items():
                f.write(f"时间: {timestamp}\n")
                f.write(f"内容: {text[:100]}{'...' if len(text) > 100 else ''}\n")
                if len(text) > 100:
                    f.write(f"     {text[100:]}\n")
                f.write('---\n')
    except Exception as e:
        print(f"保存历史失败: {e}")

def monitor_clipboard(tree):
    """后台线程: 监视剪贴板并更新GUI"""
    global _clearing, _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _last_auto_advance_text, _paste_sequence_started, _search_active, _current_search_text, _current_use_regex

    while True:
        try:
            text = pyperclip.paste()
            current_time = time.time()
            
            if text and text.strip() and not _clearing and not _copying_back and not _auto_advancing:
                
                if text == _last_auto_advance_text and current_time - last_clipboard_change_time < 3.0:
                    continue
                
                if (auto_advance_enabled and 
                    text in history and 
                    current_time - last_clipboard_change_time < 2.0):
                    continue
                
                if text in history:
                    del history[text]
                   
                else:
                    print(f"Added to history: {text[:30]}...")
                
                timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(current_time))
                history[text] = timestamp
                last_clipboard_change_time = current_time
                
                while len(history) > MAX_HISTORY:
                    history.popitem(last=False)
                
                current_index = 0
                _paste_sequence_started = False
                _last_auto_advance_text = ""
                
                save_history_to_file()
                
                if _search_active:
                    tree.after(0, lambda: refresh_treeview(tree, _current_search_text, _current_use_regex))
                else:
                    tree.after(0, lambda: refresh_treeview(tree))
                
        except Exception as e:
            print(f"Clipboard error: {e}")
        time.sleep(0.5)

def monitor_paste_events():
    """监视Ctrl+V粘贴事件"""
    global auto_advance_enabled
    
    def on_paste():
        if auto_advance_enabled and history:
            advance_to_next_item()
            return
    
    try:
        keyboard.add_hotkey("ctrl+v", on_paste, suppress=False)
        print("Paste monitoring enabled - Ctrl+V will auto-advance!")
        return True
    except Exception as e:
        print(f"Could not monitor paste events: {e}")
        return False

def advance_to_next_item():
    """自动前进到历史中的下一个项目"""
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _last_auto_advance_text, _paste_sequence_started
    
    if not history or not auto_advance_enabled:
        return
    
    items_list = list(history.keys())
    if len(items_list) == 0:
        return
    
    if not _paste_sequence_started:
        current_index = 0
        _paste_sequence_started = True
    else:
        current_index = (current_index + 1) % len(items_list)
    
    _auto_advancing = True
    _copying_back = True
    
    current_text = items_list[current_index]
    
    last_clipboard_change_time = time.time()
    _last_auto_advance_text = current_text
    pyperclip.copy(current_text)
    
    def re_enable():
        global _copying_back, _auto_advancing
        time.sleep(1.2)
        _copying_back = False
        _auto_advancing = False
    
    threading.Thread(target=re_enable, daemon=True).start()

def refresh_treeview(tree, search_text="", use_regex=False):
    """刷新TreeView"""
    for item in tree.get_children():
        tree.delete(item)
    
    items_list = list(history.keys())
    timestamps_list = list(history.values())
    
    if not items_list:
        return
    
    for i, (item, timestamp) in enumerate(zip(items_list, timestamps_list)):
        display_text = item[:50] + ("..." if len(item) > 50 else "")
        
        if search_text:
            if use_regex:
                try:
                    if not re.search(search_text, item, re.IGNORECASE):
                        continue
                except:
                    continue
            else:
                if search_text.lower() not in item.lower():
                    continue
        
        tag = 'current' if i == current_index else ''
        tree.insert('', 'end', values=(i+1, display_text, timestamp), tags=(tag,))

def toggle_auto_advance():
    """切换自动前进模式"""
    global auto_advance_enabled, _paste_sequence_started
    auto_advance_enabled = not auto_advance_enabled
    _paste_sequence_started = False
    return auto_advance_enabled

def reset_to_newest():
    """重置到最新的剪贴板项目"""
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started
    if history:
        current_index = len(history) - 1
        _paste_sequence_started = False
        items_list = list(history.keys())
        newest_item = items_list[current_index]
        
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

def reset_to_start_sequence():
    """重置到粘贴序列的开始"""
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started
    if history:
        current_index = 0
        _paste_sequence_started = False
        items_list = list(history.keys())
        oldest_item = items_list[current_index]
        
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

def copy_selected(tree):
    """将选中的项目复制回剪贴板"""
    global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started
    
    try:
        selection = tree.selection()
        if selection:
            item = tree.item(selection[0])
            index = int(item['values'][0]) - 1
            items_list = list(history.keys())
            selected_text = items_list[index]
            
            current_index = index
            _paste_sequence_started = False
            
            _copying_back = True
            _auto_advancing = True
            last_clipboard_change_time = time.time()
            pyperclip.copy(selected_text)
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
            
    except Exception as e:
        print(f"Copy failed: {e}")

def show_detail(tree, text_widget):
    """显示选中项目的详细信息"""
    try:
        selection = tree.selection()
        if selection:
            item = tree.item(selection[0])
            index = int(item['values'][0]) - 1
            timestamp = item['values'][2]
            items_list = list(history.keys())
            selected_text = items_list[index]
            
            text_widget.delete(1.0, tk.END)
            text_widget.insert(1.0, f"序号: {index+1}\n时间: {timestamp}\n\n{selected_text}")
    except Exception as e:
        print(f"Show detail failed: {e}")

def clear_history(tree, text_widget):
    """清除历史记录"""
    global history, _clearing, current_index, _paste_sequence_started
    _clearing = True
    history.clear()
    current_index = 0
    _paste_sequence_started = False
    pyperclip.copy("")
    
    for item in tree.get_children():
        tree.delete(item)
    text_widget.delete(1.0, tk.END)
    
    save_history_to_file()
    
    time.sleep(0.6)
    _clearing = False

def search_history(tree, search_entry, use_regex_var):
    """搜索历史记录"""
    global _search_active, _current_search_text, _current_use_regex
    search_text = search_entry.get()
    use_regex = use_regex_var.get()
    _search_active = bool(search_text)
    _current_search_text = search_text
    _current_use_regex = use_regex
    refresh_treeview(tree, search_text, use_regex)

def clear_search(search_entry, tree):
    """清除搜索状态"""
    global _search_active, _current_search_text, _current_use_regex
    search_entry.delete(0, tk.END)
    _search_active = False
    _current_search_text = ""
    _current_use_regex = False
    refresh_treeview(tree)

def on_tree_select(event, tree, text_widget):
    """TreeView选择事件"""
    show_detail(tree, text_widget)

def on_double_click(event, tree):
    """双击事件"""
    try:
        item = tree.identify_row(event.y)
        if item:
            tree.selection_set(item)
            tree.after(10, lambda: copy_selected(tree))
    except Exception as e:
        print(f"Double-click failed: {e}")

def main():
    app = ttkb.Window(title="剪切板历史管理器", themename="superhero", size=(800, 700))
    app.attributes('-topmost', True)
    app.attributes('-alpha', 0.95)

    load_history_from_file()

    title_label = ttkb.Label(app, text="剪切板历史管理器", font=("Arial", 16, "bold"))
    title_label.pack(pady=10)

    status_frame = ttkb.Frame(app)
    status_frame.pack(pady=5, fill=X, padx=10)
    
    status_label = ttkb.Label(status_frame, text="自动前进: 关闭", font=("Arial", 11), bootstyle="danger")
    status_label.pack(side=LEFT)

    def update_status():
        status_text = "自动前进: 开启" if auto_advance_enabled else "自动前进: 关闭"
        status_label.config(text=status_text, bootstyle="success" if auto_advance_enabled else "danger")
        app.after(1000, update_status)
    
    update_status()

    search_frame = ttkb.Frame(app)
    search_frame.pack(pady=5, fill=X, padx=10)
    
    search_label = ttkb.Label(search_frame, text="搜索:", font=("Arial", 10))
    search_label.pack(side=LEFT, padx=5)
    
    search_entry = ttkb.Entry(search_frame, font=("Arial", 10), width=30)
    search_entry.pack(side=LEFT, padx=5, fill=X, expand=True)
    
    use_regex_var = tk.BooleanVar(value=False)
    regex_check = ttkb.Checkbutton(search_frame, text="正则表达式", variable=use_regex_var, bootstyle="primary")
    regex_check.pack(side=LEFT, padx=5)
    
    search_btn = ttkb.Button(search_frame, text="搜索", command=lambda: search_history(tree, search_entry, use_regex_var), bootstyle="primary")
    search_btn.pack(side=LEFT, padx=5)
    
    clear_search_btn = ttkb.Button(search_frame, text="清除", command=lambda: clear_search(search_entry, tree), bootstyle="secondary")
    clear_search_btn.pack(side=LEFT, padx=5)

    paned_window = ttkb.Panedwindow(app, orient=VERTICAL)
    paned_window.pack(fill=BOTH, expand=True, padx=10, pady=5)

    tree_frame = ttkb.Frame(paned_window)
    paned_window.add(tree_frame, weight=3)

    columns = ('序号', '内容', '时间')
    tree = ttkb.Treeview(tree_frame, columns=columns, show='headings', bootstyle="primary")
    
    tree.heading('序号', text='序号')
    tree.heading('内容', text='内容')
    tree.heading('时间', text='时间')
    
    tree.column('序号', width=50, anchor=CENTER)
    tree.column('内容', width=400)
    tree.column('时间', width=150, anchor=CENTER)
    
    tree.tag_configure('current', background='#4a90e2', foreground='white')
    
    scrollbar = ttkb.Scrollbar(tree_frame, orient=VERTICAL, command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    
    tree.pack(side=LEFT, fill=BOTH, expand=True)
    scrollbar.pack(side=RIGHT, fill=Y)

    detail_frame = ttkb.Frame(paned_window)
    paned_window.add(detail_frame, weight=2)
    
    detail_label = ttkb.Label(detail_frame, text="详细内容:", font=("Arial", 10, "bold"))
    detail_label.pack(anchor=W, padx=5, pady=2)
    
    detail_text = tk.Text(detail_frame, font=("Arial", 10), wrap=tk.WORD, bg="#2b3e50", fg="white")
    detail_scrollbar = ttkb.Scrollbar(detail_frame, orient=VERTICAL, command=detail_text.yview)
    detail_text.configure(yscrollcommand=detail_scrollbar.set)
    
    detail_text.pack(side=LEFT, fill=BOTH, expand=True)
    detail_scrollbar.pack(side=RIGHT, fill=Y)

    tree.bind('<<TreeviewSelect>>', lambda e: on_tree_select(e, tree, detail_text))
    tree.bind('<Double-1>', lambda e: on_double_click(e, tree))

    control_frame = ttkb.Frame(app)
    control_frame.pack(pady=5)

    def toggle_button():
        enabled = toggle_auto_advance()
        toggle_advance_btn.config(
            text="关闭自动前进" if enabled else "开启自动前进",
            bootstyle="success" if enabled else "danger"
        )
        refresh_treeview(tree)

    toggle_advance_btn = ttkb.Button(control_frame, text="开启自动前进", command=toggle_button, bootstyle="danger")
    toggle_advance_btn.pack(side=LEFT, padx=5)

    reset_btn = ttkb.Button(control_frame, text="重置到最新", command=lambda: [reset_to_newest(), app.after(100, lambda: refresh_treeview(tree))], bootstyle="warning")
    reset_btn.pack(side=LEFT, padx=5)

    reset_sequence_btn = ttkb.Button(control_frame, text="重置到开始", command=lambda: [reset_to_start_sequence(), app.after(100, lambda: refresh_treeview(tree))], bootstyle="info")
    reset_sequence_btn.pack(side=LEFT, padx=5)

    btn_frame = ttkb.Frame(app)
    btn_frame.pack(pady=5)

    copy_btn = ttkb.Button(btn_frame, text="复制选中", command=lambda: [copy_selected(tree), app.after(100, lambda: refresh_treeview(tree))], bootstyle="primary")
    copy_btn.pack(side=LEFT, padx=5)

    clear_btn = ttkb.Button(btn_frame, text="清除历史", command=lambda: clear_history(tree, detail_text), bootstyle="danger")
    clear_btn.pack(side=LEFT, padx=5)

    quit_btn = ttkb.Button(btn_frame, text="退出", command=app.destroy, bootstyle="secondary")
    quit_btn.pack(side=LEFT, padx=5)

    instructions = [
        "使用说明:",
        "1. 复制内容会自动记录到历史",
        "2. 点击条目查看详细内容",
        "3. 双击条目复制到剪贴板",
        "4. 开启自动前进后，Ctrl+V自动粘贴下一条"
    ]
    
    for instruction in instructions:
        info_label = ttkb.Label(app, text=instruction, font=("Arial", 9), bootstyle="secondary")
        info_label.pack()

    refresh_treeview(tree)

    threading.Thread(target=monitor_clipboard, args=(tree,), daemon=True).start()
    
    paste_monitoring = monitor_paste_events()
    if not paste_monitoring:
        pass

    app.mainloop()

if __name__ == "__main__":
    main()
