import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import os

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
    history_with_time = []
    history = {}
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
        except Exception as e:
            print(f"Error loading history: {e}")
    return history_with_time, history

history_with_time, history = load_history_from_file()

print("\n=== History entries ===")
for i, item in enumerate(history_with_time):
    print(f"Index {i}: content='{item['content']}' | time='{item['time']}'")

app = ttk.Window(themename="darkly")
app.title("Test Treeview")
app.geometry("800x400")

columns = ('序号', '内容', '时间')
tree = ttk.Treeview(app, columns=columns, show='headings', bootstyle="info")

tree.heading('序号', text='序号')
tree.heading('内容', text='内容')
tree.heading('时间', text='时间')

tree.column('序号', width=60, anchor=tk.CENTER)
tree.column('内容', width=500)
tree.column('时间', width=150, anchor=tk.CENTER)

def refresh_treeview(tree):
    for item in tree.get_children():
        tree.delete(item)
    
    items_to_show = [(idx, item) for idx, item in enumerate(history_with_time)]
    
    for display_idx, (original_idx, item) in enumerate(items_to_show):
        print(f"Inserting: iid={original_idx}, display={display_idx+1}, content='{item['content']}'")
        tree.insert('', 'end', values=(display_idx + 1, item['content'], item['time']), iid=str(original_idx))

refresh_treeview(tree)

def on_select(event):
    selection = tree.selection()
    print(f"\nSelection event: {selection}")
    if selection:
        try:
            idx = int(selection[0])
            print(f"Selected index: {idx}")
            if 0 <= idx < len(history_with_time):
                item = history_with_time[idx]
                print(f"Selected item: {item['content']}")
                print(f"Full content:\n{item['full_content']}")
        except Exception as e:
            print(f"Error: {e}")

tree.bind('<<TreeviewSelect>>', on_select)

tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

print("\n=== Tree children ===")
for child in tree.get_children():
    print(f"  Child iid: {child}, values: {tree.item(child, 'values')}")

def close():
    app.quit()
    app.destroy()

app.after(5000, close)

print("\n=== Starting mainloop ===")
app.mainloop()
print("Done!")
