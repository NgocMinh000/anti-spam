"""Create one portable HTML report, including fonts, data and local downloads."""
from pathlib import Path
from base64 import b64encode
import re
web=Path(__file__).resolve().parent
def uri(file,mime):
    return f'data:{mime};base64,'+b64encode((web/file).read_bytes()).decode('ascii')
html=(web/'index.html').read_text()
fonts=(web/'fonts/fonts.css').read_text()
fonts=re.sub(r'url\(([^)]+)\)',lambda m:'url('+uri('fonts/'+m[1],'font/woff2')+')',fonts)
style=(web/'app.css').read_text().replace('dot.svg',uri('dot.svg','image/svg+xml'))
html=html.replace('mark.svg',uri('mark.svg','image/svg+xml')).replace('<link rel="stylesheet" href="fonts/fonts.css"><link rel="stylesheet" href="app.css">','<style>'+fonts+style+'</style>')
for name in ['data','charts','app','research','features','controls']:
    script=(web/(name+'.js')).read_text().replace('</script','<\\/script')
    for file,mime in [('AntiSpam_V8_Recall_T4.ipynb','application/octet-stream'),('KET-QUA-V7.md','text/markdown'),('artifacts/v7/run/comparison.csv','text/csv')]:
        script=script.replace('href="../'+file+'" download','href="../'+file+'"')
        script=script.replace('href="../'+file+'"','href="'+uri('../'+file,mime)+'" download="'+Path(file).name+'"')
    html=html.replace('<script src="'+name+'.js"></script>','<script>'+script+'</script>')
for font in ['ibmplexsans','ibmplexmono']:
    html+='\n<!-- '+(web/f'fonts/{font}-OFL.txt').read_text().replace('--','- -')+' -->'
(web.parent/'AntiSpam.html').write_text(html)
print('AntiSpam.html',len(html))