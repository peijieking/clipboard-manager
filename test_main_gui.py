import tkinter as tk
from tkinter import messagebox
import pyperclip
import time
import threading
from collections import OrderedDict
import re
import os
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

history = OrderedDict()
history_with_time = []
MAX_HISTORY = 100
HISTORY_FILE = "clipboard_history.md"
ENTRY_SEPARATOR = "=== CLIPBOARD ENTRY ==="

def get_first_line(text, max_length=80):
    """Get first line of text, truncated to max_length"""
    if not text:
        return ""
    first_line = text.split('\n')[0].strip()
    if len(first_line) > max_length:
        return first_line[:max_length] + "..."
    return first_line

def load_history_from_file():
    """从文件加载剪切板历史"""
    global history_with_time, history
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                entries = content.split(f"\n{ENTRY_SEPARATOR}\n")
                temp_entries = []
                for entry in entries:
                    if entry.strip():
                        lines = entry.strip().split('\n')
                        if len(lines) >= 2:
                            time_line = lines[0].replace('**时间**: ', '').strip()
                            full_content = '\n'.join(lines[1:])
                            if full_content:
                                temp_entries.append({
                                    'content': get_first_line(full_content),
                                    'time': time_line,
                                    'full_content': full_content
                                })
                                history[full_content] = True
                history_with_time = list(reversed(temp_entries))
            print(f"Loaded {len(history_with_time)} entries from file")
            for i, item in enumerate(history_with_time):
                print(f"  {i}: content=[{item['content']}]")
        except Exception as e:
            print(f"Error loading history: {e}")

def refresh_treeview(tree, filter_text=None, use_regex=False):
    """Refresh treeview with current history"""
    print("\n=== refresh_treeview ===")
    for item in tree.get_children():
        tree.delete(item)
    
    items_to_show = []
    
    if filter_text and filter_text.strip():
        for original_idx, item in enumerate(history_with_time):
            content = item['full_content']
            try:
                if use_regex:
                    if re.search(filter_text, content, re.IGNORECASE):
                        items_to_show.append((original_idx, item))
                else:
                    if filter_text.lower() in content.lower():
                        items_to_show.append((original_idx, item))
            except re.error as e:
                print(f"Regex error: {e}")
    else:
        items_to_show = [(idx, item) for idx, item in enumerate(history_with_time)]
    
    print(f"Items to show: {len(items_to_show)}")
    for display_idx, (original_idx, item) in enumerate(items_to_show):
        print(f"  Inserting display={display_idx+1}, original_idx={original_idx}, iid={str(original_idx)}, content=[{item['content']}]")
        tree.insert('', 'end', values=(display_idx + 1, item['content'], item['time']), iid=str(original_idx))

def on_tree_select(event, tree, detail_text):
    """Handle treeview selection to show details"""
    print(f"\n=== on_tree_select ===")
    try:
        selection = tree.selection()
        print(f"Selection: {selection}")
        if selection:
            idx = int(selection[0])
            print(f"Index: {idx}")
            if 0 <= idx < len(history_with_time):
                selected_item = history_with_time[idx]
                print(f"Selected item: {selected_item['content']}")
                
                display_idx = 1
                for child in tree.get_children():
                    if child == selection[0]:
                        break
                    display_idx += 1
                
                detail_text.delete('1.0', tk.END)
                
                header = f"{'='*60}\n"
                header += f" 序号: {display_idx}  |  时间: {selected_item['time']}\n"
                header += f"{'='*60}\n\n"
                
                detail_text.insert('1.0', header + selected_item['full_content'])
                print(f"Updated detail text")
            else:
                print(f"Index {idx} out of range!")
    except Exception as e:
        print(f"Selection error: {e}")
        import traceback
        traceback.print_exc()

def main():
    app = ttk.Window(themename="darkly")
    app.title("测试 - 剪切板历史管理器")
    app.geometry("1000x700")
    
    load_history_from_file()

    paned_window = ttk.Panedwindow(app, orient=VERTICAL)
    paned_window.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    tree_frame = ttk.LabelFrame(app, text="剪切板历史")
    paned_window.add(tree_frame, weight=3)

    tree_inner_frame = ttk.Frame(tree_frame)
    tree_inner_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    columns = ('序号', '内容', '时间')
    tree = ttk.Treeview(tree_inner_frame, columns=columns, show='headings', bootstyle="info")
    
    tree.heading('序号', text='序号')
    tree.heading('内容', text='内容')
    tree.heading('时间', text='时间')
    
    tree.column('序号', width=60, anchor=tk.CENTER)
    tree.column('内容', width=600)
    tree.column('时间', width=150, anchor=tk.CENTER)
    
    scrollbar = ttk.Scrollbar(tree_inner_frame, orient=tk.VERTICAL, command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    
    tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    detail_frame = ttk.LabelFrame(app, text="详细内容")
    paned_window.add(detail_frame, weight=2)

    detail_inner_frame = ttk.Frame(detail_frame)
    detail_inner_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    detail_text = tk.Text(detail_inner_frame, font=("Consolas", 11), wrap=tk.WORD, bg="#2b2b2b", fg="white")
    detail_scrollbar = ttk.Scrollbar(detail_inner_frame, orient=tk.VERTICAL, command=detail_text.yview)
    detail_text.configure(yscrollcommand=detail_scrollbar.set)
    
    detail_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    detail_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    tree.bind('<<TreeviewSelect>>', lambda e: on_tree_select(e, tree, detail_text))
    
    # 添加点击调试
    def on_click(event):
        print(f"\n=== Click at y={event.y} ===")
        row = tree.identify_row(event.y)
        print(f"Identify row: {row}")
        if row:
            print(f"Row values: {tree.item(row, 'values')}")
    
    tree.bind('<Button-1>', on_click)

    refresh_treeview(tree)
    
    print("\n=== Tree children ===")
    for child in tree.get_children():
        print(f"  {child}: {tree.item(child, 'values')}")

    def quit_app():
        app.destroy()
    
    quit_btn = ttk.Button(app, text="退出", command=quit_app)
    quit_btn.pack(pady=5)

    app.mainloop()

if __name__ == "__main__":
    main()
