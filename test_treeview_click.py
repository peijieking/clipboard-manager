import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import os

HISTORY_FILE = 'clipboard_history.md'
ENTRY_SEPARATOR = '=== CLIPBOARD ENTRY ==='

def get_first_line(text, max_length=80):
    if not text:
        return ''
    first_line = text.split('\n')[0].strip()
    if len(first_line) > max_length:
        return first_line[:max_length] + '...'
    return first_line

def load_history():
    history_with_time = []
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
            entries = content.split(f'\n{ENTRY_SEPARATOR}\n')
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
            return list(reversed(temp_entries))
    return []

history_with_time = load_history()

def on_tree_select(event):
    print(f"\n=== Treeview Select Event ===")
    selection = tree.selection()
    print(f"Selection: {selection}")
    if selection:
        idx = int(selection[0])
        print(f"Index: {idx}")
        if 0 <= idx < len(history_with_time):
            item = history_with_time[idx]
            print(f"Selected item: content='{item['content']}'")
            print(f"Full content:\n{item['full_content']}")

def on_click(event):
    print(f"\n=== Click Event ===")
    item = tree.identify_row(event.y)
    print(f"Clicked row: {item}")
    if item:
        print(f"Item values: {tree.item(item, 'values')}")

app = ttk.Window(themename="darkly")
app.geometry("800x400")

columns = ('序号', '内容', '时间')
tree = ttk.Treeview(app, columns=columns, show='headings', bootstyle="info")

tree.heading('序号', text='序号')
tree.heading('内容', text='内容')
tree.heading('时间', text='时间')

tree.column('序号', width=60, anchor=tk.CENTER)
tree.column('内容', width=500)
tree.column('时间', width=150, anchor=tk.CENTER)

scrollbar = ttk.Scrollbar(app, orient=tk.VERTICAL, command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)

tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

# 绑定事件
tree.bind('<<TreeviewSelect>>', on_tree_select)
tree.bind('<Button-1>', on_click)

# 填充数据
for i, item in enumerate(history_with_time):
    tree.insert('', 'end', values=(i+1, item['content'], item['time']), iid=str(i))
    print(f"Inserted iid={i}: {item['content']}")

print("\n=== Tree children ===")
print(f"Children: {tree.get_children()}")

app.mainloop()
