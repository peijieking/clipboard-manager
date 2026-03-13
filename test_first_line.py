import os
HISTORY_FILE = 'clipboard_history.md'
ENTRY_SEPARATOR = '=== CLIPBOARD ENTRY ==='

def get_first_line(text, max_length=80):
    """Get first line of text, truncated to max_length"""
    if not text:
        return ""
    # Skip empty lines at the beginning
    lines = text.split('\n')
    for line in lines:
        stripped = line.strip()
        if stripped:
            if len(stripped) > max_length:
                return stripped[:max_length] + "..."
            return stripped
    return ""

history_with_time = []
history = {}

if os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
        content = f.read()
        entries = content.split(f"\n{ENTRY_SEPARATOR}\n")
        temp_entries = []
        for entry in entries:
            if entry.strip():
                lines = entry.strip().split('\n')
                print(f'\nEntry raw: {repr(entry[:100])}')
                print(f'Lines: {lines}')
                if len(lines) >= 2:
                    time_line = lines[0].replace('**时间**: ', '').strip()
                    full_content = '\n'.join(lines[1:])
                    print(f'Full content: {repr(full_content)}')
                    print(f'First line: {repr(get_first_line(full_content))}')
                    if full_content:
                        temp_entries.append({
                            'content': get_first_line(full_content),
                            'time': time_line,
                            'full_content': full_content
                        })
                        history[full_content] = True
        history_with_time = list(reversed(temp_entries))

print('\n=== Final history_with_time ===')
for i, item in enumerate(history_with_time):
    print(f'{i}: content={repr(item["content"])}, full_content starts with={repr(item["full_content"][:50])}')

# 特别检查 index 9 (这是第二条测试内容)
print('\n=== Checking entry with 用于测试详细内容 ===')
for i, item in enumerate(history_with_time):
    if '测试' in item['full_content'] and '详细内容' in item['full_content']:
        print(f'Found at index {i}:')
        print(f'  content: {repr(item["content"])}')
        print(f'  full_content:\n{item["full_content"]}')
