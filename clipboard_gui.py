import tkinter as tk
from tkinter import ttk
import pyperclip
import time
import threading
from collections import OrderedDict
import keyboard
import re
import os
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *

HISTORY_FILE = "clipboard_history.md"
MAX_HISTORY = 100

history = OrderedDict()
_clearing = False
_copying_back = False
current_index = 0
auto_advance_enabled = False
last_clipboard_change_time = 0
_auto_advancing = False
_last_auto_advance_text = ""
_paste_sequence_started = False

def load_history_from_file():
    """从文件加载剪切板历史"""
    global history
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                entries = content.split('---\n')
                for entry in entries:
                    if entry.strip():
                        lines = entry.strip().split('\n')
                        if len(lines) >= 3:
                            text_line = lines[1].replace('**内容:** ', '')
                            time_line = lines[2].replace('**时间:** ', '')
                            if text_line and text_line not in history:
                                history[text_line] = {'time': time_line}
                print(f"已从文件加载 {len(history)} 条历史记录")
        except Exception as e:
            print(f"加载历史记录失败: {e}")

def save_history_to_file():
    """保存剪切板历史到文件"""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            for text, data in history.items():
                f.write('---\n')
                f.write(f"**序号:** {list(history.keys()).index(text) + 1}\n")
                f.write(f"**内容:** {text}\n")
                f.write(f"**时间:** {data['time']}\n")
                f.write('\n')
    except Exception as e:
        print(f"保存历史记录失败: {e}")

def monitor_clipboard(treeview):
    """后台线程: 监控剪贴板并更新GUI"""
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
                    text in history and
                    current_time - last_clipboard_change_time < 2.0):
                    continue

                if text in history:
                    old_time = history[text]['time']
                    del history[text]
                    history[text] = {'time': old_time}
                else:
                    print(f"Added to history: {text[:30]}...")
                    history[text] = {'time': time.strftime("%Y-%m-%d %H:%M:%S")}
                last_clipboard_change_time = current_time

                while len(history) > MAX_HISTORY:
                    history.popitem(last=False)

                current_index = 0
                _paste_sequence_started = False
                _last_auto_advance_text = ""

                treeview.after(0, lambda: refresh_treeview(treeview))
                save_history_to_file()

        except Exception as e:
            print(f"Clipboard error: {e}")
        time.sleep(0.5)

def monitor_paste_events():
    """监控Ctrl+V粘贴事件"""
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
    """自动前进到历史中的下一个条目"""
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

def refresh_treeview(treeview, filter_text=None, is_regex=False):
    """刷新TreeView"""
    for item in treeview.get_children():
        treeview.delete(item)

    items_list = list(history.keys())

    if not items_list:
        return

    filtered_items = []
    for i, item in enumerate(reversed(items_list)):
        timestamp = history[item]['time']
        actual_index = len(items_list) - i

        if filter_text:
            if is_regex:
                try:
                    if not re.search(filter_text, item, re.IGNORECASE):
                        continue
                except:
                    if filter_text.lower() not in item.lower():
                        continue
            else:
                if filter_text.lower() not in item.lower():
                    continue

        filtered_items.append((actual_index, item, timestamp))

    for idx, (actual_index, item, timestamp) in enumerate(filtered_items):
        display_text = item[:50] + ("..." if len(item) > 50 else "")
        treeview.insert('', 'end', iid=str(idx), values=(actual_index, display_text, timestamp), text=item)

def on_treeview_select(event, treeview, text_widget):
    """TreeView选择事件处理"""
    selection = treeview.selection()
    if not selection:
        return

    item = treeview.item(selection[0])
    full_text = item.get('text', '')
    
    if full_text:
        text_widget.delete(1.0, tk.END)
        text_widget.insert(tk.END, full_text)
    else:
        values = item['values']
        if values:
            items_list = list(history.keys())
            index = int(values[0]) - 1
            if 0 <= index < len(items_list):
                full_text = items_list[index]
                text_widget.delete(1.0, tk.END)
                text_widget.insert(tk.END, full_text)

def toggle_auto_advance():
    """切换自动前进模式"""
    global auto_advance_enabled, _paste_sequence_started
    auto_advance_enabled = not auto_advance_enabled
    _paste_sequence_started = False

    if auto_advance_enabled:
        print("Auto-advance enabled! Each Ctrl+V will move to the next item automatically!")
    else:
        print("Auto-advance disabled - normal clipboard behavior")

    return auto_advance_enabled

def reset_to_newest(treeview):
    """重置到最新的剪贴板条目"""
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
        refresh_treeview(treeview)

def reset_to_start_sequence(treeview):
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
        refresh_treeview(treeview)

def copy_selected(treeview):
    """复制选中的条目到剪贴板"""
    global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started

    try:
        selection = treeview.selection()
        if selection:
            item = treeview.item(selection[0])
            values = item['values']
            if not values:
                return

            items_list = list(history.keys())
            display_index = int(values[0]) - 1
            actual_index = len(items_list) - 1 - display_index
            selected_text = items_list[actual_index]

            current_index = actual_index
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

def clear_history(treeview, text_widget):
    """清除历史"""
    global history, _clearing, current_index, _paste_sequence_started
    _clearing = True
    history.clear()
    current_index = 0
    _paste_sequence_started = False
    pyperclip.copy("")

    for item in treeview.get_children():
        treeview.delete(item)

    text_widget.delete(1.0, tk.END)

    if os.path.exists(HISTORY_FILE):
        os.remove(HISTORY_FILE)

    time.sleep(0.6)
    _clearing = False

def on_double_click(event, treeview):
    """双击复制"""
    copy_selected(treeview)

def search(treeview, search_entry, is_regex_var):
    """搜索功能"""
    filter_text = search_entry.get().strip()
    is_regex = is_regex_var.get()
    refresh_treeview(treeview, filter_text if filter_text else None, is_regex)

def main():
    load_history_from_file()

    app = ttkb.Window(themename="darkly")
    app.title("智能剪贴板管理器")
    app.geometry("900x700")

    app.attributes('-topmost', True)
    app.attributes('-alpha', 0.95)

    title_frame = ttk.Frame(app)
    title_frame.pack(pady=10, fill=X)

    title_label = ttk.Label(title_frame, text="智能剪贴板管理器",
                           font=("Microsoft YaHei", 18, "bold"))
    title_label.pack()

    status_frame = ttk.Frame(app)
    status_frame.pack(pady=5, fill=X)

    status_label = ttk.Label(status_frame, text="自动前进: 关闭",
                            font=("Microsoft YaHei", 11),
                            bootstyle="danger")
    status_label.pack()

    search_frame = ttk.Frame(app)
    search_frame.pack(pady=5, fill=X, padx=10)

    search_entry = ttk.Entry(search_frame, font=("Microsoft YaHei", 11))
    search_entry.pack(side=LEFT, fill=X, expand=True, padx=5)

    is_regex_var = tk.BooleanVar(value=False)
    regex_check = ttk.Checkbutton(search_frame, text="正则表达式",
                                  variable=is_regex_var,
                                  bootstyle="success-round-toggle")
    regex_check.pack(side=LEFT, padx=5)

    search_btn = ttk.Button(search_frame, text="搜索",
                           command=lambda: search(treeview, search_entry, is_regex_var),
                           bootstyle="primary")
    search_btn.pack(side=LEFT, padx=5)

    clear_search_btn = ttk.Button(search_frame, text="清除搜索",
                                 command=lambda: [search_entry.delete(0, tk.END), search(treeview, search_entry, is_regex_var)],
                                 bootstyle="secondary")
    clear_search_btn.pack(side=LEFT, padx=5)

    main_paned = ttk.PanedWindow(app, orient=VERTICAL)
    main_paned.pack(fill=BOTH, expand=True, padx=10, pady=5)

    treeview_frame = ttk.Frame(main_paned)
    main_paned.add(treeview_frame, weight=3)

    columns = ('序号', '内容', '时间')
    treeview = ttk.Treeview(treeview_frame, columns=columns, show='headings',
                           style="Treeview")
    treeview.heading('序号', text='序号')
    treeview.heading('内容', text='内容')
    treeview.heading('时间', text='时间')
    treeview.column('序号', width=60, anchor=CENTER)
    treeview.column('内容', width=500, anchor=W)
    treeview.column('时间', width=150, anchor=CENTER)

    scrollbar_y = ttk.Scrollbar(treeview_frame, orient=VERTICAL, command=treeview.yview)
    scrollbar_y.pack(side=RIGHT, fill=Y)
    treeview.configure(yscrollcommand=scrollbar_y.set)

    scrollbar_x = ttk.Scrollbar(treeview_frame, orient=HORIZONTAL, command=treeview.xview)
    scrollbar_x.pack(side=BOTTOM, fill=X)
    treeview.configure(xscrollcommand=scrollbar_x.set)

    treeview.pack(fill=BOTH, expand=True)

    detail_frame = ttk.Frame(main_paned)
    main_paned.add(detail_frame, weight=2)

    detail_label = ttk.Label(detail_frame, text="详细信息",
                            font=("Microsoft YaHei", 11, "bold"))
    detail_label.pack(anchor=W, padx=5)

    text_widget = tk.Text(detail_frame, font=("Microsoft YaHei", 11),
                         wrap=tk.WORD, bg="#2b2b2b", fg="white")
    text_widget.pack(fill=BOTH, expand=True, padx=5, pady=5)

    detail_scrollbar = ttk.Scrollbar(detail_frame, orient=VERTICAL, command=text_widget.yview)
    detail_scrollbar.pack(side=RIGHT, fill=Y)
    text_widget.configure(yscrollcommand=detail_scrollbar.set)

    control_frame = ttk.Frame(app)
    control_frame.pack(pady=5, fill=X, padx=10)

    def toggle_button():
        enabled = toggle_auto_advance()
        if enabled:
            toggle_advance_btn.config(text="关闭自动前进", bootstyle="success")
            status_label.config(text="自动前进: 开启", bootstyle="success")
        else:
            toggle_advance_btn.config(text="启用自动前进", bootstyle="danger")
            status_label.config(text="自动前进: 关闭", bootstyle="danger")
        refresh_treeview(treeview)

    toggle_advance_btn = ttk.Button(control_frame, text="启用自动前进",
                                   command=toggle_button,
                                   bootstyle="danger")
    toggle_advance_btn.pack(side=LEFT, padx=5)

    reset_btn = ttk.Button(control_frame, text="重置到最新",
                          command=lambda: reset_to_newest(treeview),
                          bootstyle="warning")
    reset_btn.pack(side=LEFT, padx=5)

    reset_sequence_btn = ttk.Button(control_frame, text="重置到开始",
                                   command=lambda: reset_to_start_sequence(treeview),
                                   bootstyle="info")
    reset_sequence_btn.pack(side=LEFT, padx=5)

    btn_frame = ttk.Frame(app)
    btn_frame.pack(pady=5, fill=X, padx=10)

    copy_btn = ttk.Button(btn_frame, text="复制选中",
                         command=lambda: copy_selected(treeview),
                         bootstyle="primary")
    copy_btn.pack(side=LEFT, padx=5)

    clear_btn = ttk.Button(btn_frame, text="清除历史",
                          command=lambda: clear_history(treeview, text_widget),
                          bootstyle="danger")
    clear_btn.pack(side=LEFT, padx=5)

    quit_btn = ttk.Button(btn_frame, text="退出", command=app.destroy,
                         bootstyle="secondary")
    quit_btn.pack(side=LEFT, padx=5)

    instructions_frame = ttk.Frame(app)
    instructions_frame.pack(pady=5, fill=X, padx=10)

    instructions = [
        "使用说明:",
        "1. 复制多个内容项",
        "2. 启用自动前进模式",
        "3. 按Ctrl+V连续粘贴，将自动切换到下一个内容项",
        "4. 点击列表项查看详细内容，双击复制到剪贴板",
        "5. 使用搜索框过滤历史记录，支持正则表达式"
    ]

    for instruction in instructions:
        info_label = ttk.Label(instructions_frame, text=instruction,
                              font=("Microsoft YaHei", 9),
                              bootstyle="secondary")
        info_label.pack(anchor=W)

    treeview.bind('<<TreeviewSelect>>', lambda e: on_treeview_select(e, treeview, text_widget))
    treeview.bind('<Double-1>', lambda e: on_double_click(e, treeview))

    threading.Thread(target=monitor_clipboard, args=(treeview,), daemon=True).start()

    paste_monitoring = monitor_paste_events()
    if not paste_monitoring:
        pass

    refresh_treeview(treeview)

    app.mainloop()

if __name__ == "__main__":
    main()
