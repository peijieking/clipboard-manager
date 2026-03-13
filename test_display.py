import os
import re
from collections import OrderedDict

history = OrderedDict()
history_with_time = []
HISTORY_FILE = 'clipboard_history.md'
ENTRY_SEPARATOR = '=== CLIPBOARD ENTRY ==='

def get_first_line(text, max_length=80):
    if not text:
        return ''
    first_line = text.split('\n')[0].strip()
    if len(first_line) > max_length:
        return first_line[:max_length] + '...'
    return first_line

def load_history_from_file():
    global history_with_time, history
    if os.path.exists(HISTORY_FILE):
        try:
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
                                history[full_content] = True
                history_with_time = list(reversed(temp_entries))
            print(f'Loaded {len(history_with_time)} entries')
        except Exception as e:
            print(f'Error: {e}')

load_history_from_file()

print('=== history_with_time ===')
for i, item in enumerate(history_with_time):
    print(f'{i}: content=[{item["content"]}], time={item["time"]}')

print()
print('=== Check refresh_treeview ===')
filter_text = None
use_regex = False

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
            print(f'Regex error: {e}')
else:
    items_to_show = [(idx, item) for idx, item in enumerate(history_with_time)]

print('items_to_show (display_idx, original_idx, content):')
for display_idx, (original_idx, item) in enumerate(items_to_show):
    print(f'  display={display_idx+1}, original_iid={original_idx}, content=[{item["content"]}]')

# Check what happens when we select an item
print()
print('=== Simulate selection ===')
for display_idx, (original_idx, item) in enumerate(items_to_show):
    iid = str(original_idx)
    idx = int(iid)
    print(f'Selected iid={iid}, idx={idx}, item=[{history_with_time[idx]["content"]}]')
    print(f'  Full content first line: [{history_with_time[idx]["full_content"].split(chr(10))[0]}]')
