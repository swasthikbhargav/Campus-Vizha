import os
import glob
import re

html_files = glob.glob('*.html')
button_html = '<li><a href="#" onclick="toggleTheme(); return false;" class="theme-btn" style="font-size: 18px;" title="Toggle Theme"><span class="theme-icon">☀️</span></a></li>'

for file in html_files:
    with open(file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Inject button right after opening <ul> in nav
    if 'toggleTheme()' not in content:
        content = re.sub(r'<ul[^>]*>', lambda m: m.group(0) + f'\n                {button_html}', content)
    
    # Bump JS cache busters
    content = re.sub(r'script\.js\?v=\d+', 'script.js?v=8', content)
    content = content.replace('script.js"', 'script.js?v=8"')
    
    with open(file, 'w', encoding='utf-8') as f:
        f.write(content)

print(f"Patched {len(html_files)} HTML files for Theme Switching!")
