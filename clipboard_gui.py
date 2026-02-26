import os
import re
import time
import threading
from collections import OrderedDict
from datetime import datetime

import pyperclip
import keyboard
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledText
from ttkbootstrap.tooltip import ToolTip

HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "clipboard_history.md")
MAX_HISTORY = 20

history = OrderedDict()
history_metadata = {}
_clearing = False
_copying_back = False
current_index = 0
auto_advance_enabled = False
last_clipboard_change_time = 0
_auto_advancing = False
_last_auto_advance_text = ""
_paste_sequence_started = False

def load_history_from_file():
    global history, history_metadata
    if not os.path.exists(HISTORY_FILE):
        return
    
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
        
        entries = content.split('---\n')
        for entry in entries:
            entry = entry.strip()
            if not entry:
                continue
            
            lines = entry.split('\n')
            text_lines = []
            timestamp = None
            
            for line in lines:
                if line.startswith('时间: '):
                    timestamp_str = line.replace('时间: ', '').strip()
                    try:
                        timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
                    except:
                        timestamp = datetime.now()
                elif line.startswith('内容:\n'):
                    continue
                elif not line.startswith('序号:') and not line.startswith('==='):
                    text_lines.append(line)
            
            if text_lines:
                text = '\n'.join(text_lines).strip()
                if text:
                    history[text] = True
                    history_metadata[text] = {
                        'timestamp': timestamp or datetime.now()
                    }
        
        print(f"Loaded {len(history)} items from history file")
    except Exception as e:
        print(f"Error loading history: {e}")

def save_history_to_file():
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            f.write("# 剪贴板历史记录\n\n")
            for i, (text, _) in enumerate(history.items(), 1):
                metadata = history_metadata.get(text, {})
                timestamp = metadata.get('timestamp', datetime.now())
                f.write(f"=== 条目 {i} ===\n")
                f.write(f"时间: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("内容:\n")
                f.write(f"{text}\n")
                f.write("---\n\n")
    except Exception as e:
        print(f"Error saving history: {e}")

def add_to_history(text):
    global last_clipboard_change_time
    
    if text in history:
        del history[text]
    
    history[text] = True
    history_metadata[text] = {
        'timestamp': datetime.now()
    }
    last_clipboard_change_time = time.time()
    
    while len(history) > MAX_HISTORY:
        oldest = next(iter(history))
        del history[oldest]
        if oldest in history_metadata:
            del history_metadata[oldest]
    
    save_history_to_file()

def monitor_clipboard(app):
    global _clearing, _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _last_auto_advance_text, _paste_sequence_started
    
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
                
                add_to_history(text)
                current_index = 0
                _paste_sequence_started = False
                _last_auto_advance_text = ""
                
                app.root.after(0, lambda: app.refresh_treeview(keep_selection=True))
                
        except Exception as e:
            print(f"Clipboard error: {e}")
        time.sleep(0.5)

def monitor_paste_events():
    def on_paste():
        if auto_advance_enabled and history:
            advance_to_next_item()
    
    try:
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

class ClipboardApp:
    def __init__(self):
        self.root = ttk.Window(themename="cosmo")
        self.root.title("剪贴板历史管理器")
        self.root.geometry("900x700")
        self.root.attributes('-topmost', True)
        
        self.filtered_history = None
        self._selected_item = None
        self.setup_ui()
        self.load_initial_history()
        
        threading.Thread(target=monitor_clipboard, args=(self,), daemon=True).start()
        monitor_paste_events()
    
    def setup_ui(self):
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=BOTH, expand=True)
        
        title_label = ttk.Label(main_frame, text="剪贴板历史管理器", 
                               font=("Microsoft YaHei UI", 16, "bold"))
        title_label.pack(pady=(0, 10))
        
        self.setup_status_frame(main_frame)
        self.setup_search_frame(main_frame)
        self.setup_treeview_frame(main_frame)
        self.setup_detail_frame(main_frame)
        self.setup_control_buttons(main_frame)
        self.setup_instructions(main_frame)
    
    def setup_status_frame(self, parent):
        status_frame = ttk.Frame(parent)
        status_frame.pack(fill=X, pady=5)
        
        self.status_label = ttk.Label(status_frame, text="自动前进: 关闭", 
                                      font=("Microsoft YaHei UI", 11),
                                      bootstyle="danger")
        self.status_label.pack(side=LEFT, padx=5)
        
        self.count_label = ttk.Label(status_frame, text="历史记录: 0 条", 
                                     font=("Microsoft YaHei UI", 10))
        self.count_label.pack(side=RIGHT, padx=5)
    
    def setup_search_frame(self, parent):
        search_frame = ttk.LabelFrame(parent, text="搜索", padding=5)
        search_frame.pack(fill=X, pady=5)
        
        search_input_frame = ttk.Frame(search_frame)
        search_input_frame.pack(fill=X)
        
        ttk.Label(search_input_frame, text="关键字:").pack(side=LEFT, padx=5)
        
        self.search_var = ttk.StringVar()
        self.search_entry = ttk.Entry(search_input_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=LEFT, padx=5, fill=X, expand=True)
        
        self.regex_var = ttk.BooleanVar(value=False)
        self.regex_check = ttk.Checkbutton(search_input_frame, text="正则表达式", 
                                           variable=self.regex_var)
        self.regex_check.pack(side=LEFT, padx=5)
        
        self.search_btn = ttk.Button(search_input_frame, text="搜索", 
                                     command=self.perform_search, bootstyle="primary")
        self.search_btn.pack(side=LEFT, padx=5)
        
        self.clear_search_btn = ttk.Button(search_input_frame, text="清除", 
                                           command=self.clear_search, bootstyle="secondary")
        self.clear_search_btn.pack(side=LEFT, padx=5)
        
        self.search_entry.bind('<Return>', lambda e: self.perform_search())
    
    def setup_treeview_frame(self, parent):
        tree_frame = ttk.LabelFrame(parent, text="剪贴板历史", padding=5)
        tree_frame.pack(fill=BOTH, expand=True, pady=5)
        
        columns = ('index', 'content', 'time')
        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=10)
        
        self.tree.heading('index', text='序号')
        self.tree.heading('content', text='内容')
        self.tree.heading('time', text='时间')
        
        self.tree.column('index', width=60, anchor='center')
        self.tree.column('content', width=500, anchor='w')
        self.tree.column('time', width=150, anchor='center')
        
        scrollbar = ttk.Scrollbar(tree_frame, orient=VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        self.tree.bind('<<TreeviewSelect>>', self.on_tree_select)
        self.tree.bind('<Double-1>', self.on_tree_double_click)
    
    def setup_detail_frame(self, parent):
        detail_frame = ttk.LabelFrame(parent, text="详细信息", padding=5)
        detail_frame.pack(fill=BOTH, expand=True, pady=5)
        
        self.detail_text = ScrolledText(detail_frame, height=8, wrap='word',
                                        autohide=True)
        self.detail_text.pack(fill=BOTH, expand=True)
        self.detail_text.text.configure(state='disabled')
    
    def setup_control_buttons(self, parent):
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=X, pady=10)
        
        self.toggle_btn = ttk.Button(btn_frame, text="启用自动前进", 
                                     command=self.toggle_auto_advance,
                                     bootstyle="warning")
        self.toggle_btn.pack(side=LEFT, padx=5)
        ToolTip(self.toggle_btn, text="启用后每次Ctrl+V自动切换到下一条记录")
        
        self.reset_newest_btn = ttk.Button(btn_frame, text="重置到最新", 
                                           command=self.reset_to_newest,
                                           bootstyle="info")
        self.reset_newest_btn.pack(side=LEFT, padx=5)
        
        self.reset_start_btn = ttk.Button(btn_frame, text="重置到开头", 
                                          command=self.reset_to_start,
                                          bootstyle="info")
        self.reset_start_btn.pack(side=LEFT, padx=5)
        
        self.copy_btn = ttk.Button(btn_frame, text="复制选中", 
                                   command=self.copy_selected,
                                   bootstyle="success")
        self.copy_btn.pack(side=LEFT, padx=5)
        
        self.clear_btn = ttk.Button(btn_frame, text="清空历史", 
                                    command=self.clear_history,
                                    bootstyle="danger")
        self.clear_btn.pack(side=LEFT, padx=5)
        
        self.quit_btn = ttk.Button(btn_frame, text="退出", 
                                   command=self.root.destroy,
                                   bootstyle="secondary")
        self.quit_btn.pack(side=RIGHT, padx=5)
    
    def setup_instructions(self, parent):
        instructions_frame = ttk.LabelFrame(parent, text="使用说明", padding=5)
        instructions_frame.pack(fill=X, pady=5)
        
        instructions = [
            "1. 复制多个项目后，启用\"自动前进\"模式",
            "2. 在目标位置按 Ctrl+V，将按顺序粘贴历史记录",
            "3. 双击列表项可快速复制到剪贴板",
            "4. 支持关键字搜索和正则表达式搜索"
        ]
        
        for instruction in instructions:
            ttk.Label(instructions_frame, text=instruction, 
                     font=("Microsoft YaHei UI", 9)).pack(anchor='w')
    
    def load_initial_history(self):
        load_history_from_file()
        self.refresh_treeview()
        self._schedule_status_update()
    
    def _schedule_status_update(self):
        if auto_advance_enabled:
            self.status_label.configure(text="自动前进: 开启", bootstyle="success")
        else:
            self.status_label.configure(text="自动前进: 关闭", bootstyle="danger")
        self.root.after(1000, self._schedule_status_update)
    
    def refresh_treeview(self, keep_selection=False):
        current_selection = None
        if keep_selection:
            selection = self.tree.selection()
            if selection:
                current_selection = selection[0]
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        items_list = list(history.keys())
        display_items = self.filtered_history if self.filtered_history is not None else items_list
        
        for i, text in enumerate(display_items, 1):
            metadata = history_metadata.get(text, {})
            timestamp = metadata.get('timestamp', datetime.now())
            time_str = timestamp.strftime('%Y-%m-%d %H:%M:%S')
            
            display_text = text[:100] + ("..." if len(text) > 100 else "")
            display_text = display_text.replace('\n', ' ')
            
            actual_index = i - 1
            tags = ()
            if actual_index == current_index and auto_advance_enabled:
                tags = ('active',)
            
            self.tree.insert('', 'end', values=(i, display_text, time_str), 
                            tags=tags, iid=text)
        
        self.tree.tag_configure('active', background='lightgreen')
        
        if current_selection and current_selection in display_items:
            self.tree.selection_set(current_selection)
            self.tree.focus(current_selection)
            self.tree.see(current_selection)
        
        self.count_label.configure(text=f"历史记录: {len(history)} 条")
    
    def on_tree_select(self, event):
        selection = self.tree.selection()
        if selection:
            selected_text = selection[0]
            self._selected_item = selected_text
            self.show_detail(selected_text)
    
    def on_tree_double_click(self, event):
        self.copy_selected()
    
    def show_detail(self, text):
        items_list = list(history.keys())
        if text in items_list:
            index = items_list.index(text) + 1
        else:
            index = "?"
        
        metadata = history_metadata.get(text, {})
        timestamp = metadata.get('timestamp', datetime.now())
        time_str = timestamp.strftime('%Y-%m-%d %H:%M:%S')
        
        self.detail_text.text.configure(state='normal')
        self.detail_text.text.delete('1.0', 'end')
        
        header = f"序号: {index}\n时间: {time_str}\n{'─' * 40}\n"
        self.detail_text.text.insert('1.0', header + text)
        self.detail_text.text.configure(state='disabled')
    
    def perform_search(self):
        keyword = self.search_var.get().strip()
        if not keyword:
            self.filtered_history = None
        else:
            self.filtered_history = []
            for text in history.keys():
                try:
                    if self.regex_var.get():
                        if re.search(keyword, text, re.IGNORECASE):
                            self.filtered_history.append(text)
                    else:
                        if keyword.lower() in text.lower():
                            self.filtered_history.append(text)
                except re.error:
                    if keyword.lower() in text.lower():
                        self.filtered_history.append(text)
        
        self.refresh_treeview()
    
    def clear_search(self):
        self.search_var.set('')
        self.filtered_history = None
        self.refresh_treeview()
    
    def toggle_auto_advance(self):
        global auto_advance_enabled, _paste_sequence_started
        auto_advance_enabled = not auto_advance_enabled
        _paste_sequence_started = False
        
        if auto_advance_enabled:
            self.toggle_btn.configure(text="禁用自动前进", bootstyle="success")
            self.status_label.configure(text="自动前进: 开启", bootstyle="success")
        else:
            self.toggle_btn.configure(text="启用自动前进", bootstyle="warning")
            self.status_label.configure(text="自动前进: 关闭", bootstyle="danger")
        
        self.refresh_treeview(keep_selection=True)
    
    def reset_to_newest(self):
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
            
            self.show_detail(newest_item)
            self.refresh_treeview(keep_selection=True)
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
    
    def reset_to_start(self):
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
            
            self.show_detail(oldest_item)
            self.refresh_treeview(keep_selection=True)
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
    
    def copy_selected(self):
        global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started
        
        selection = self.tree.selection()
        if selection:
            selected_text = selection[0]
            
            items_list = list(history.keys())
            if selected_text in items_list:
                current_index = items_list.index(selected_text)
            _paste_sequence_started = False
            
            _copying_back = True
            _auto_advancing = True
            last_clipboard_change_time = time.time()
            pyperclip.copy(selected_text)
            
            self.show_detail(selected_text)
            self.refresh_treeview(keep_selection=True)
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
    
    def clear_history(self):
        global history, history_metadata, _clearing, current_index, _paste_sequence_started
        
        _clearing = True
        history.clear()
        history_metadata.clear()
        current_index = 0
        _paste_sequence_started = False
        self.filtered_history = None
        
        pyperclip.copy("")
        
        self.detail_text.text.configure(state='normal')
        self.detail_text.text.delete('1.0', 'end')
        self.detail_text.text.configure(state='disabled')
        
        save_history_to_file()
        self.refresh_treeview()
        
        time.sleep(0.6)
        _clearing = False
    
    def run(self):
        self.root.mainloop()

def main():
    app = ClipboardApp()
    app.run()

if __name__ == "__main__":
    main()
