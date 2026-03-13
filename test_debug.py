import os
from collections import OrderedDict

history = OrderedDict()
history_with_time = []
HISTORY_FILE = 'clipboard_history.md'
ENTRY_SEPARATOR = '=== CLIPBOARD ENTRY ==='

def get_first_line(text, max_length=80):
    if not text:
        return ''
    # 使用 splitlines 而不是 split('\n') 来处理所有换行符
    lines = text.splitlines()
    first_line = lines[0].strip() if lines else ''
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
                            print(f'Entry time: {time_line}')
                            print(f'  Full content: {repr(full_content)}')
                            print(f'  First line: [{get_first_line(full_content)}]')
                            print()
                            if full_content:
                                temp_entries.append({
                                    'content': get_first_line(full_content),
                                    'time': time_line,
                                    'full_content': full_content
                                })
                                history[full_content] = True
                history_with_time = list(reversed(temp_entries))
        except Exception as e:
            print(f'Error: {e}')

load_history_from_file()

print('=== Final history_with_time ===')
for i, item in enumerate(history_with_time):
    print(f'{i}: content=[{item["content"]}], time={item["time"]}')
