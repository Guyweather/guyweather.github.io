"""Bundle the reviewed static form for offline file opening. Forecasts need internet."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
html = (root / 'preview.html').read_text()
modules = ['publication_gate', 'irrigation_inputs', 'staged_farmer_form', 'planner']
source = []
for name in modules:
    code = (root / 'research' / (name+'.mjs')).read_text()
    code = re.sub(r'^import [^;]+;', '', code, flags=re.M)
    source.append(code.replace('export ', ''))
tag = '<script type="module" src="research/planner.mjs"></script>'
assert html.count(tag) == 1 and all('</script' not in s for s in source)
(root / 'Guyana-Weather-Preview.html').write_text(
    html.replace(tag, '<script type="module">\n'+'\n'.join(source)+'\n</script>'))
