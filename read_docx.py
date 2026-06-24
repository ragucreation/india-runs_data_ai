import zipfile
import xml.etree.ElementTree as ET
import os

# Get directory of this script
script_dir = os.path.dirname(os.path.abspath(__file__))

def read_docx(file_path):
    try:
        with zipfile.ZipFile(file_path) as docx:
            xml_content = docx.read('word/document.xml')
            root = ET.fromstring(xml_content)
            
            # Namespace map for MS Word XML elements
            ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            
            # Extract text from paragraph elements (<w:p>) and text runs (<w:t>)
            paragraphs = []
            for paragraph in root.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'):
                texts = []
                for text in paragraph.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'):
                    texts.append(text.text)
                if texts:
                    paragraphs.append("".join(texts))
                else:
                    paragraphs.append("")
            return "\n".join(paragraphs)
    except Exception as e:
        return f"Error reading {file_path}: {e}"

docx_files = ['README.docx', 'job_description.docx', 'redrob_signals_doc.docx', 'submission_spec.docx']

for f in docx_files:
    full_path = os.path.join(script_dir, f)
    if os.path.exists(full_path):
        print("="*60)
        print(f"FILE: {f}")
        print("="*60)
        text = read_docx(full_path)
        # Write to a text file for viewing
        txt_path = os.path.join(script_dir, f.replace('.docx', '.txt'))
        with open(txt_path, 'w', encoding='utf-8') as out_f:
            out_f.write(text)
        print(f"Extracted and saved to {txt_path}. First 300 characters:")
        print(text[:300])
        print("\n")
    else:
        print(f"File not found: {full_path}")
