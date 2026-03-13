import os
ENTRY_SEPARATOR = '=== CLIPBOARD ENTRY ==='
HISTORY_FILE = 'clipboard_history.md'

history_with_time = []
history = {}

with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
    content = f.read()
    entries = content.split('\n' + ENTRY_SEPARATOR + '\n')
    temp_entries = []
    print('Processing', len(entries), 'entries')
    for entry in entries:
        if entry.strip():
            lines = entry.strip().split('\n')
            print('  Lines:', len(lines))
            if len(lines) >= 2:
                time_line = lines[0].replace('**时间**: ', '').strip()
                full_content = '\n'.join(lines[1:])
                print('    Time:', time_line)
                print('    Content:', repr(full_content[:50]))
                if full_content:
                    temp_entries.append({
                        'content': full_content.split('\n')[0].strip(),
                        'time': time_line,
                        'full_content': full_content
                    })
                    history[full_content] = True

history_with_time = list(reversed(temp_entries))
print('\nFinal count:', len(history_with_time))
for i, item in enumerate(history_with_time):
    print(i, ':', item['content'])
