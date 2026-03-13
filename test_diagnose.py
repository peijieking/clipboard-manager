import re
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

history_with_time = []
history = {}

if os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
        content = f.read()
        entries = content.split(f'\n{ENTRY_SEPARATOR}\n')
        temp_entries = []
        for entry in entries:
            if entry.strip():
                lines = entry.strip().split('\n')
                print(f'\nEntry lines: {lines}')
                if len(lines) >= 2:
                    time_line = lines[0].replace('**时间**: ', '').strip()
                    full_content = '\n'.join(lines[1:])
                    print(f'Full content: [{full_content}]')
                    print(f'First line: [{get_first_line(full_content)}]')
                    if full_content:
                        temp_entries.append({
                            'content': get_first_line(full_content),
                            'time': time_line,
                            'full_content': full_content
                        })
        history_with_time = list(reversed(temp_entries))
        print(f'\nTotal entries: {len(history_with_time)}')
        for i, item in enumerate(history_with_time):
            print(f'{i}: content=[{item["content"]}], time=[{item["time"]}]')

print("\n=== 检查refresh_treeview逻辑 ===")
items_to_show = [(idx, item) for idx, item in enumerate(history_with_time)]
for display_idx, (original_idx, item) in enumerate(items_to_show):
    print(f'display={display_idx+1}, original_idx={original_idx}, content=[{item["content"]}], iid={str(original_idx)}')
