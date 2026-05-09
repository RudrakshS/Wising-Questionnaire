import json

log_path = r'C:\Users\Lenovo\.gemini\antigravity\brain\83502633-2cbc-4d7d-ba8c-876b3055d9f6\.system_generated\logs\overview.txt'
out_path = r'i:\Stocksy\Questionaire\Wising-Questionnaire\conversation_83502633.md'

with open(log_path, 'r', encoding='utf-8') as f, open(out_path, 'w', encoding='utf-8') as out:
    out.write('# Conversation 83502633-2cbc-4d7d-ba8c-876b3055d9f6\n\n')
    for line in f:
        try:
            entry = json.loads(line)
            role = entry.get('source', '')
            if role == 'USER_EXPLICIT':
                role = 'USER'
            elif role == 'MODEL':
                role = 'ASSISTANT'
            
            content = entry.get('content', '')
            if content:
                out.write(f'## {role}\n\n{content}\n\n---\n\n')
            
            tools = entry.get('tool_calls', [])
            for tc in tools:
                name = tc.get('name')
                args_json = json.dumps(tc.get('args', {}), indent=2)
                out.write(f'**Tool Call**: `{name}`\n```json\n{args_json}\n```\n\n')
        except Exception as e:
            pass
