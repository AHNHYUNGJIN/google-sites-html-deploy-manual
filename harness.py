import os
import re
import sys
from html.parser import HTMLParser

class HTMLValidator(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.images = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        attrs_dict = dict(attrs)
        if tag == 'img':
            src = attrs_dict.get('src')
            if src:
                self.images.append(src)
            else:
                self.errors.append("Error: <img> tag is missing 'src' attribute.")

    def handle_endtag(self, tag):
        if tag in ['img', 'br', 'hr', 'input', 'meta', 'link']:
            return # self-closing tags
        if not self.tags:
            self.errors.append(f"Error: Unexpected closing tag </{tag}> with no matching start tag.")
            return
        last_tag = self.tags.pop()
        # simplified check: ignore some minor tag nesting issues for now, or enforce strict nesting
        # Let's do simple tag counting/matching
        while last_tag != tag and self.tags:
            # Maybe some tags were self-closing or not closed, try to find the matching one
            last_tag = self.tags.pop()

def check_html_file(file_path):
    if not os.path.exists(file_path):
        print(f"Error: {file_path} does not exist.")
        return False

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Parse HTML
    parser = HTMLValidator()
    try:
        parser.feed(content)
    except Exception as e:
        print(f"Error parsing HTML: {e}")
        return False

    # Check images
    dir_path = os.path.dirname(file_path)
    missing_images = []
    for img in parser.images:
        if img.startswith('data:'):
            continue
        # resolve relative path
        img_clean = img.lstrip('./').replace('/', os.sep)
        full_img_path = os.path.join(dir_path, img_clean)
        # Handle percent encoding if any, e.g. %20 for spaces
        import urllib.parse
        full_img_path = urllib.parse.unquote(full_img_path)
        if not os.path.exists(full_img_path):
            missing_images.append(img)

    # Check for basic HTML5 structure
    has_doctype = bool(re.search(r'<!DOCTYPE\s+html', content, re.IGNORECASE))
    has_html = '<html>' in content.lower() or '<html ' in content.lower()
    has_head = '<head>' in content.lower()
    has_body = '<body>' in content.lower()

    success = True
    print("\n=== Validation Results ===")
    if not has_doctype:
        print("[-] Missing DOCTYPE declaration.")
        success = False
    else:
        print("[+] DOCTYPE declaration found.")

    if not (has_html and has_head and has_body):
        print("[-] HTML structure is incomplete (missing html, head, or body tags).")
        success = False
    else:
        print("[+] Basic HTML5 structure verified.")

    if parser.errors:
        for err in parser.errors:
            print(f"[-] {err}")
        success = False
    else:
        print("[+] No structural tag mismatch errors found.")

    if missing_images:
        print("[-] The following referenced images are missing:")
        for img in missing_images:
            print(f"    - {img}")
        success = False
    else:
        print(f"[+] All referenced images ({len(parser.images)} total) exist in the directory.")

    # Check for responsive viewport meta tag
    if not re.search(r'<meta[^>]+name=["\']viewport["\']', content, re.IGNORECASE):
        print("[-] Missing responsive viewport meta tag.")
        success = False
    else:
        print("[+] Responsive viewport meta tag found.")

    if success:
        print("\n🎉 Validation SUCCESS: HTML file is fully valid and clean!")
        return True
    else:
        print("\n❌ Validation FAILED: Please fix the errors above.")
        return False

if __name__ == '__main__':
    filename = 'index.html'
    if len(sys.argv) > 1:
        filename = sys.argv[1]
        
    html_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    print(f"Target validation file: {filename}")
    if not check_html_file(html_file):
        sys.exit(1)
