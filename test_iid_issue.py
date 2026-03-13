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

def refresh_treeview(tree, filter_text=None, use_regex=False):
    """Refresh treeview with current history - 复制原代码逻辑"""
    for item in tree.get_children():
        tree.delete(item)
    
    items_to_show = []
    
    if filter_text and filter_text.strip():
        pass
    else:
        items_to_show = [(idx, item) for idx, item in enumerate(history_with_time)]
    
    print("\n=== 插入数据 ===")
    for display_idx, (original_idx, item) in enumerate(items_to_show):
        print(f"display={display_idx+1}, original_idx={original_idx}, iid={str(original_idx)}, content={item['content']}")
        tree.insert('', 'end', values=(display_idx + 1, item['content'], item['time']), iid=str(original_idx))

def on_tree_select(event, tree, detail_text):
    """Handle treeview selection to show details - 复制原代码逻辑"""
    print(f"\n=== on_tree_select ===")
    try:
        selection = tree.selection()
        print(f"Selection: {selection}")
        if selection:
            idx = int(selection[0])
            print(f"Selected idx: {idx}")
            if 0 <= idx < len(history_with_time):
                selected_item = history_with_time[idx]
                print(f"Selected item: {selected_item['content']}")
                
                # Get display index
                display_idx = 1
                for child in tree.get_children():
                    print(f"  Child: {child}, checking if equals {selection[0]}")
                    if child == selection[0]:
                        break
                    display_idx += 1
                
                print(f"Display index: {display_idx}")
                
                header = f"{'='*60}\n"
                header += f" 序号: {display_idx}  |  时间: {selected_item['time']}\n"
                header += f"{'='*60}\n\n"
                
                print(f"Header:\n{header}")
    except Exception as e:
        print(f"Selection error: {e}")
        import traceback
        traceback.print_exc()

app = ttk.Window(themename="darkly")
app.geometry("900x500")

# PanedWindow
paned_window = ttk.Panedwindow(app, orient=VERTICAL)
paned_window.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

# Tree frame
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

# Detail frame
detail_frame = ttk.LabelFrame(app, text="详细内容")
paned_window.add(detail_frame, weight=2)

detail_inner_frame = ttk.Frame(detail_frame)
detail_inner_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

detail_text = tk.Text(detail_inner_frame, font=("Consolas", 11), wrap=tk.WORD, bg="#2b2b2b", fg="white")
detail_scrollbar = ttk.Scrollbar(detail_inner_frame, orient=tk.VERTICAL, command=detail_text.yview)
detail_text.configure(yscrollcommand=detail_scrollbar.set)

detail_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
detail_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

# Bind events
tree.bind('<<TreeviewSelect>>', lambda e: on_tree_select(e, tree, detail_text))

# 检查Treeview的行高度设置
print(f"\n=== Treeview配置 ===")
print(f"Style: {tree.cget('style')}")
print(f"Row height: {tree.cget('height')}")

# 使用ttkstyle检查
style = ttk.Style()
print(f"Treeview row height from style: {style.lookup('Treeview', 'rowheight')}")

# 填充数据
refresh_treeview(tree)

print("\n=== Tree children ===")
children = tree.get_children()
for child in children:
    print(f"  {child}: {tree.item(child, 'values')}")

# 添加一个按钮来检查问题
def check_clickability():
    print("\n=== 检查所有行 ===")
    children = tree.get_children()
    for i, child in enumerate(children):
        item = tree.item(child)
        print(f"Row {i}, iid={child}:")
        print(f"  values: {item['values']}")
        print(f"  tags: {item['tags']}")
        print(f"  open: {item['open']}")
        print(f"  visible: 是")

check_btn = ttk.Button(app, text="检查点击问题", command=check_clickability)
check_btn.pack(pady=5)

app.mainloop()
