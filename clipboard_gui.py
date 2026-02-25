import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import pyperclip
import time
import threading
import re
from datetime import datetime
import os

class ClipboardHistory:
    def __init__(self):
        self.items = []
        self.timestamps = []
        self.MAX_HISTORY = 100

    def add(self, text):
        timestamp = datetime.now()
        if text in self.items:
            idx = self.items.index(text)
            self.items.pop(idx)
            self.timestamps.pop(idx)
        
        self.items.append(text)
        self.timestamps.append(timestamp)
        
        while len(self.items) > self.MAX_HISTORY:
            self.items.pop(0)
            self.timestamps.pop(0)
        
        return len(self.items) - 1

    def get_all(self):
        return list(zip(self.items, self.timestamps))

    def get_reversed(self):
        return list(reversed(list(zip(self.items, self.timestamps))))

    def get(self, index):
        if 0 <= index < len(self.items):
            return self.items[index], self.timestamps[index]
        return None, None

    def get_by_display_index(self, display_index):
        actual_index = len(self.items) - 1 - display_index
        if 0 <= actual_index < len(self.items):
            return self.items[actual_index], self.timestamps[actual_index]
        return None, None

    def clear(self):
        self.items.clear()
        self.timestamps.clear()

    def __len__(self):
        return len(self.items)

    def __contains__(self, item):
        return item in self.items

    def index(self, item):
        return self.items.index(item)

history = ClipboardHistory()
_clearing = False
_copying_back = False
current_index = 0
auto_advance_enabled = False
last_clipboard_change_time = 0
_auto_advancing = False
_last_auto_advance_text = ""
_paste_sequence_started = False

HISTORY_FILE = "clipboard_history.md"

detail_text_global = None
selected_item_text = None

def save_history():
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            f.write("# 剪贴板历史记录\n\n")
            f.write(f"> 最后更新: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("---\n\n")
            for i, (text, ts) in enumerate(history.get_reversed()):
                f.write(f"## 记录 {i + 1}\n\n")
                f.write(f"**时间:** {ts.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write(f"**内容:**\n\n{text}\n\n")
                f.write("---\n\n")
    except Exception as e:
        print(f"保存历史失败: {e}")

def load_history():
    global history
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                pattern = r'## 记录 \d+\n\n\*\*时间:\*\* ([^\n]+)\n\n\*\*内容:\*\*\n\n(.*?)(?=\n---|\n## 记录|$)'
                matches = re.findall(pattern, content, re.DOTALL)
                
                loaded_items = []
                loaded_timestamps = []
                for timestamp_str, text in reversed(matches):
                    try:
                        ts = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
                        loaded_items.append(text.strip())
                        loaded_timestamps.append(ts)
                    except:
                        continue
                
                history.items = loaded_items[-history.MAX_HISTORY:]
                history.timestamps = loaded_timestamps[-history.MAX_HISTORY:]
                print(f"已加载 {len(history)} 条历史记录")
        except Exception as e:
            print(f"加载历史失败: {e}")

def monitor_clipboard(treeview):
    global _clearing, _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _last_auto_advance_text, _paste_sequence_started

    while True:
        try:
            text = pyperclip.paste()
            current_time = time.time()
            
            if text and text.strip() and not _clearing and not _copying_back and not _auto_advancing:
                
                if text == _last_auto_advance_text and current_time - last_clipboard_change_time < 3.0:
                    time.sleep(0.5)
                    continue
                
                if (auto_advance_enabled and 
                    text in history and 
                    current_time - last_clipboard_change_time < 2.0):
                    time.sleep(0.5)
                    continue
                
                is_new = text not in history
                
                if text in history:
                    idx = history.index(text)
                    history.items.pop(idx)
                    history.timestamps.pop(idx)
                
                history.add(text)
                last_clipboard_change_time = current_time
                current_index = 0
                _paste_sequence_started = False
                _last_auto_advance_text = ""
                
                if is_new:
                    print(f"Added to history: {text[:30]}...")
                    treeview.after(0, lambda: refresh_treeview(treeview, preserve_selection=True))
                    save_history()
                
        except Exception as e:
            print(f"Clipboard error: {e}")
        time.sleep(0.5)

def advance_to_next_item():
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _last_auto_advance_text, _paste_sequence_started
    
    if not history or not auto_advance_enabled:
        return
    
    items_list = history.items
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

def get_filtered_items():
    all_items = history.get_reversed()
    filter_text = filter_var.get()
    use_regex = regex_var.get()
    
    if not filter_text:
        return all_items
    
    filtered = []
    for text, ts in all_items:
        if use_regex:
            try:
                if re.search(filter_text, text, re.IGNORECASE):
                    filtered.append((text, ts))
            except:
                if filter_text.lower() in text.lower():
                    filtered.append((text, ts))
        else:
            if filter_text.lower() in text.lower():
                filtered.append((text, ts))
    return filtered

def refresh_treeview(treeview, filter_text=None, use_regex=None, preserve_selection=False):
    global selected_item_text
    
    selection = treeview.selection()
    current_selected_text = None
    if selection and preserve_selection:
        item = treeview.item(selection[0])
        values = item['values']
        if len(values) >= 2:
            current_selected_text = None
            display_items = get_filtered_items() if (filter_var.get() if 'filter_var' in dir() else None) else history.get_reversed()
            display_idx = int(values[0]) - 1
            if 0 <= display_idx < len(display_items):
                current_selected_text = display_items[display_idx][0]
    
    for item in treeview.get_children():
        treeview.delete(item)
    
    if filter_text is None:
        filter_text = filter_var.get() if 'filter_var' in dir() and filter_var else ""
    if use_regex is None:
        use_regex = regex_var.get() if 'regex_var' in dir() and regex_var else False
    
    display_items = []
    all_items = history.get_reversed()
    
    if filter_text:
        filtered = []
        for text, ts in all_items:
            if use_regex:
                try:
                    if re.search(filter_text, text, re.IGNORECASE):
                        filtered.append((text, ts))
                except:
                    if filter_text.lower() in text.lower():
                        filtered.append((text, ts))
            else:
                if filter_text.lower() in text.lower():
                    filtered.append((text, ts))
        display_items = filtered
    else:
        display_items = all_items
    
    total_count = len(history)
    select_index = -1
    
    for i, (text, ts) in enumerate(display_items):
        display_text = text.replace('\n', '\\n').replace('\r', '')
        display_text = display_text[:50] + ("..." if len(display_text) > 50 else "")
        time_str = ts.strftime('%H:%M:%S')
        actual_number = total_count - (len(all_items) - 1 - all_items.index((text, ts)))
        treeview.insert('', END, iid=str(i), values=(actual_number, display_text, time_str))
        
        if current_selected_text and text == current_selected_text:
            select_index = i
    
    if select_index >= 0:
        treeview.selection_set(str(select_index))
        treeview.see(str(select_index))
        if detail_text_global:
            item = treeview.item(str(select_index))
            values = item['values']
            display_num = int(values[0])
            all_items_list = history.get_reversed()
            for idx, (t, ts) in enumerate(all_items_list):
                if (len(history) - (len(all_items_list) - 1 - idx)) == display_num:
                    detail_text_global.delete('1.0', END)
                    detail_text_global.insert(END, f"序号: {display_num}\n")
                    detail_text_global.insert(END, f"时间: {ts.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    detail_text_global.insert(END, "="*40 + "\n")
                    detail_text_global.insert(END, t)
                    break

def toggle_auto_advance():
    global auto_advance_enabled, _paste_sequence_started
    auto_advance_enabled = not auto_advance_enabled
    _paste_sequence_started = False
    
    if auto_advance_enabled:
        print("Auto-advance enabled!")
    else:
        print("Auto-advance disabled")
    
    return auto_advance_enabled

def reset_to_newest():
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started
    if history:
        current_index = len(history) - 1
        _paste_sequence_started = False
        newest_item = history.items[current_index]
        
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

def copy_selected(treeview, detail_text):
    global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started, selected_item_text
    
    try:
        selection = treeview.selection()
        if selection:
            item = treeview.item(selection[0])
            values = item['values']
            display_number = int(values[0])
            
            all_items = history.get_reversed()
            total_count = len(history)
            
            selected_text = None
            selected_ts = None
            for idx, (t, ts) in enumerate(all_items):
                item_num = total_count - (len(all_items) - 1 - idx)
                if item_num == display_number:
                    selected_text = t
                    selected_ts = ts
                    break
            
            if selected_text is None:
                filtered_items = get_filtered_items()
                idx_in_filtered = treeview.index(selection[0])
                if 0 <= idx_in_filtered < len(filtered_items):
                    selected_text, selected_ts = filtered_items[idx_in_filtered]
            
            if selected_text and selected_text in history.items:
                actual_index = history.items.index(selected_text)
                current_index = actual_index
            
            _paste_sequence_started = False
            _copying_back = True
            _auto_advancing = True
            last_clipboard_change_time = time.time()
            pyperclip.copy(selected_text)
            selected_item_text = selected_text
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
            
            detail_text.delete('1.0', END)
            detail_text.insert(END, f"序号: {display_number}\n")
            if selected_ts:
                detail_text.insert(END, f"时间: {selected_ts.strftime('%Y-%m-%d %H:%M:%S')}\n")
            detail_text.insert(END, "="*40 + "\n")
            detail_text.insert(END, selected_text)
            
    except Exception as e:
        print(f"Copy failed: {e}")

def clear_history(treeview, detail_text):
    global _clearing, current_index, _paste_sequence_started, selected_item_text
    _clearing = True
    history.clear()
    current_index = 0
    _paste_sequence_started = False
    selected_item_text = None
    pyperclip.copy("")
    
    for item in treeview.get_children():
        treeview.delete(item)
    
    detail_text.delete('1.0', END)
    
    save_history()
    
    time.sleep(0.6)
    _clearing = False

def on_tree_select(event, treeview, detail_text):
    global selected_item_text
    selection = treeview.selection()
    if selection:
        item = treeview.item(selection[0])
        values = item['values']
        display_number = int(values[0])
        
        all_items = history.get_reversed()
        total_count = len(history)
        
        for idx, (t, ts) in enumerate(all_items):
            item_num = total_count - (len(all_items) - 1 - idx)
            if item_num == display_number:
                detail_text.delete('1.0', END)
                detail_text.insert(END, f"序号: {item_num}\n")
                detail_text.insert(END, f"时间: {ts.strftime('%Y-%m-%d %H:%M:%S')}\n")
                detail_text.insert(END, "="*40 + "\n")
                detail_text.insert(END, t)
                selected_item_text = t
                return
        
        filtered_items = get_filtered_items()
        idx_in_filtered = treeview.index(selection[0])
        if 0 <= idx_in_filtered < len(filtered_items):
            text, ts = filtered_items[idx_in_filtered]
            detail_text.delete('1.0', END)
            detail_text.insert(END, f"序号: {display_number}\n")
            detail_text.insert(END, f"时间: {ts.strftime('%Y-%m-%d %H:%M:%S')}\n")
            detail_text.insert(END, "="*40 + "\n")
            detail_text.insert(END, text)
            selected_item_text = text

def on_double_click(event, treeview, detail_text):
    copy_selected(treeview, detail_text)

def on_search(event=None):
    refresh_treeview(treeview_global, filter_var.get(), regex_var.get())

def clear_search():
    filter_var.set("")
    refresh_treeview(treeview_global, "", False)

def toggle_regex():
    on_search()

treeview_global = None
filter_var = None
regex_var = None

def main():
    global treeview_global, filter_var, regex_var, detail_text_global
    
    app = ttk.Window(themename="superhero")
    app.title("剪贴板历史管理器")
    app.geometry("900x700")
    
    app.attributes('-topmost', True)
    app.attributes('-alpha', 0.95)
    
    load_history()
    
    main_frame = ttk.Frame(app, padding=10)
    main_frame.pack(fill=BOTH, expand=YES)
    
    title_label = ttk.Label(main_frame, text="剪贴板历史管理器", 
                           font=("微软雅黑", 16, "bold"))
    title_label.pack(pady=(0, 10))
    
    status_frame = ttk.Frame(main_frame)
    status_frame.pack(fill=X, pady=(0, 10))
    
    status_label = ttk.Label(status_frame, text="自动循环: 关闭", 
                            bootstyle="danger")
    status_label.pack(side=LEFT)
    
    history_count_label = ttk.Label(status_frame, text=f"历史记录: {len(history)} 条")
    history_count_label.pack(side=RIGHT)
    
    search_frame = ttk.LabelFrame(main_frame, text="搜索", padding=5)
    search_frame.pack(fill=X, pady=(0, 10))
    
    filter_var = ttk.StringVar()
    search_entry = ttk.Entry(search_frame, textvariable=filter_var, width=50)
    search_entry.pack(side=LEFT, padx=5, fill=X, expand=YES)
    search_entry.bind('<KeyRelease>', on_search)
    search_entry.bind('<Return>', on_search)
    
    regex_var = ttk.BooleanVar(value=False)
    regex_check = ttk.Checkbutton(search_frame, text="正则表达式", 
                                  variable=regex_var,
                                  command=toggle_regex,
                                  bootstyle="round-toggle")
    regex_check.pack(side=LEFT, padx=5)
    
    clear_search_btn = ttk.Button(search_frame, text="清除搜索", 
                                  command=clear_search,
                                  bootstyle="outline-secondary")
    clear_search_btn.pack(side=LEFT, padx=5)
    
    treeview_frame = ttk.LabelFrame(main_frame, text="剪切板历史", padding=5)
    treeview_frame.pack(fill=BOTH, expand=YES, pady=(0, 10))
    
    columns = ("序号", "内容", "时间")
    treeview = ttk.Treeview(treeview_frame, columns=columns, show="headings",
                            selectmode="browse", bootstyle="info")
    
    treeview.heading("序号", text="序号")
    treeview.heading("内容", text="内容")
    treeview.heading("时间", text="时间")
    
    treeview.column("序号", width=60, anchor=CENTER)
    treeview.column("内容", width=600, anchor=W)
    treeview.column("时间", width=100, anchor=CENTER)
    
    scrollbar_y = ttk.Scrollbar(treeview_frame, orient=VERTICAL, command=treeview.yview)
    scrollbar_y.pack(side=RIGHT, fill=Y)
    treeview.configure(yscrollcommand=scrollbar_y.set)
    
    treeview.pack(fill=BOTH, expand=YES)
    treeview_global = treeview
    
    detail_frame = ttk.LabelFrame(main_frame, text="详细内容", padding=5)
    detail_frame.pack(fill=X, pady=(0, 10))
    
    detail_text = ttk.Text(detail_frame, height=6, wrap=WORD, font=("微软雅黑", 10))
    detail_text.pack(fill=X)
    detail_text_global = detail_text
    
    scrollbar_detail = ttk.Scrollbar(detail_frame, orient=VERTICAL, command=detail_text.yview)
    scrollbar_detail.pack(side=RIGHT, fill=Y)
    detail_text.configure(yscrollcommand=scrollbar_detail.set)
    
    button_frame = ttk.Frame(main_frame)
    button_frame.pack(fill=X, pady=5)
    
    left_buttons = ttk.Frame(button_frame)
    left_buttons.pack(side=LEFT)
    
    right_buttons = ttk.Frame(button_frame)
    right_buttons.pack(side=RIGHT)
    
    def toggle_button():
        enabled = toggle_auto_advance()
        if enabled:
            toggle_btn.config(text="关闭自动循环", bootstyle="success")
            status_label.config(text="自动循环: 开启", bootstyle="success")
        else:
            toggle_btn.config(text="启用自动循环", bootstyle="danger")
            status_label.config(text="自动循环: 关闭", bootstyle="danger")
    
    toggle_btn = ttk.Button(left_buttons, text="启用自动循环", 
                            command=toggle_button, bootstyle="danger")
    toggle_btn.pack(side=LEFT, padx=2)
    
    reset_btn = ttk.Button(left_buttons, text="重置到最新", 
                          command=lambda: [reset_to_newest(), refresh_treeview(treeview)],
                          bootstyle="outline-info")
    reset_btn.pack(side=LEFT, padx=2)
    
    copy_btn = ttk.Button(left_buttons, text="复制选中", 
                         command=lambda: copy_selected(treeview, detail_text),
                         bootstyle="outline-primary")
    copy_btn.pack(side=LEFT, padx=2)
    
    clear_btn = ttk.Button(right_buttons, text="清空历史", 
                          command=lambda: clear_history(treeview, detail_text),
                          bootstyle="outline-danger")
    clear_btn.pack(side=LEFT, padx=2)
    
    quit_btn = ttk.Button(right_buttons, text="退出", command=app.destroy,
                         bootstyle="outline-secondary")
    quit_btn.pack(side=LEFT, padx=2)
    
    info_frame = ttk.Frame(main_frame)
    info_frame.pack(fill=X, pady=(10, 0))
    
    info_text = ttk.Label(info_frame, 
                         text="提示: 双击条目复制 | Ctrl+V粘贴时自动循环 | 搜索支持关键字和正则表达式",
                         bootstyle="secondary", font=("微软雅黑", 9))
    info_text.pack()
    
    treeview.bind('<<TreeviewSelect>>', lambda e: on_tree_select(e, treeview, detail_text))
    treeview.bind('<Double-1>', lambda e: on_double_click(e, treeview, detail_text))
    
    def update_status():
        history_count_label.config(text=f"历史记录: {len(history)} 条")
        app.after(1000, update_status)
    
    update_status()
    
    refresh_treeview(treeview, "", False)
    
    threading.Thread(target=monitor_clipboard, args=(treeview,), daemon=True).start()
    
    app.mainloop()

if __name__ == "__main__":
    main()
