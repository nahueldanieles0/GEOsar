import html
with open(r'C:\Users\balta\OneDrive\Documentos\GitHub\GEOsar\templates\index.html', 'r', encoding='utf-8') as f:
    content = f.read()
print(f'Longitud: {len(content)} chars')
print(f'Tiene </html>: {"</html>" in content}')
print(f'Tiene <script>: {"<script>" in content}')
open_tags = content.count('<div')
close_tags = content.count('</div>')
print(f'Divs: {open_tags} open, {close_tags} close')
script_open = content.count('<script>')
script_close = content.count('</script>')
print(f'Script tags: {script_open} open, {script_close} close')