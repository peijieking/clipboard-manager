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

def load_history_from_file():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
            entries = content.split(f"\n{ENTRY_SEPARATOR}\n")
            temp_entries = []
            for entry in entries:
                if entry.strip():
                    lines = entry.strip().split('\n')
                    print(f"\nEntry raw lines: {lines}")
                    if len(lines) >= 2:
                        time_line = lines[0].replace('**时间**: ', '').strip()
                        full_content = '\n'.join(lines[1:])
                        print(f"Time: {time_line}")
                        print(f"Full content repr: {repr(full_content)}")
                        print(f"First line: {get_first_line(full_content)}")
                        if full_content:
                            temp_entries.append({
                                'content': get_first_line(full_content),
                                'time': time_line,
                                'full_content': full_content
                            })
            history_with_time = list(reversed(temp_entries))
            print(f"\n=== Final list ===")
            for i, item in enumerate(history_with_time):
                print(f"{i}: content='{item['content']}'")
            return history_with_time
    return []

history = load_history_from_file()

# 检查是否有空内容
print("\n=== 检查空内容 ===")
for i, item in enumerate(history):
    if not item['content'].strip():
        print(f"WARNING: Item {i} has empty content!")
        print(f"  Full content: {repr(item['full_content'])}")
