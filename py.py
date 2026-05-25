from pathlib import Path
import json

rag_dir = Path('rag_docs')
print('rag_docs exists:', rag_dir.exists())
print('pdf count:', len(list(rag_dir.rglob('*.pdf'))))

import pypdf
for path in rag_dir.rglob('*.pdf'):
    reader = pypdf.PdfReader(str(path))
    text = "\n".join((page.extract_text() or "") for page in reader.pages)
    print(f"{path.name}: extracted_chars={len(text.strip())}")

index_path = Path('rag_index.json')
print('rag_index exists:', index_path.exists())
if index_path.exists():
    data = json.loads(index_path.read_text(encoding='utf-8'))
    print('index items:', len(data.get('items', [])))