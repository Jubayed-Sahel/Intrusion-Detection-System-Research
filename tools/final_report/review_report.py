from pathlib import Path
import pypdfium2 as pdfium
from pypdf import PdfReader
from docx import Document
from PIL import Image,ImageOps,ImageDraw
import json,re,sys

base=Path(__file__).resolve().parents[2]/'tmp/final_report'
pdfpath=Path(sys.argv[1])
out=base/pdfpath.stem
out.mkdir(exist_ok=True)
pdf=pdfium.PdfDocument(pdfpath);reader=PdfReader(pdfpath)
texts=[re.sub(r'^\s*(?:[ivxlcdm]+|\d+)\s+','', ' '.join((p.extract_text() or '').split())) for p in reader.pages]
doc=Document(base.parents[1]/'output/report/CSE498R_Final_Report.docx')
headings=[p.text for p in doc.paragraphs if p.style.name in ('Heading 1','Heading 2')]
caps=json.loads((base/'build_audit.json').read_text())['captions']
body_start=next(i for i,t in enumerate(texts) if t.startswith('Chapter 1 Introduction'))
def roman(num):
 result=''
 for v,s in [(100,'c'),(90,'xc'),(50,'l'),(40,'xl'),(10,'x'),(9,'ix'),(5,'v'),(4,'iv'),(1,'i')]:
  while num>=v:result+=s;num-=v
 return result
pages={};missing=[]
for h in headings+[x[1] for x in caps]:
 candidates=[i for i,t in enumerate(texts) if h in t and (i>=body_start if re.match(r'Chapter |[1-5]\.\d|References|Appendix|A\.|Figure |Table ',h) else t.startswith(h))]
 if not candidates:missing.append(h);continue
 idx=candidates[-1];pages[h]=str(idx-body_start+1) if idx>=body_start else roman(idx+1)
old=json.loads((base/'pages.json').read_text()) if (base/'pages.json').exists() else {}
(base/'pages.json').write_text(json.dumps(pages,indent=2))
changed={h:(old.get(h),v) for h,v in pages.items() if old.get(h)!=v}
print('Pages',len(pdf),'body start',body_start+1,'mapped',len(pages),'changed',len(changed),'missing',missing)
(out/'pagination.json').write_text(json.dumps(dict(pages=len(pdf),body_start=body_start+1,changes=changed,missing=missing),indent=2))
(out/'text.json').write_text(json.dumps(texts,ensure_ascii=False,indent=2),encoding='utf-8')
ims=[]
for i in range(len(pdf)):
 im=pdf[i].render(scale=1.3).to_pil();im.save(out/f'page-{i+1}.png');ims.append(im)
for start in range(0,len(ims),12):
 grid=Image.new('RGB',(1020,470*((min(12,len(ims)-start)+2)//3)),'#ddd')
 for j,im in enumerate(ims[start:start+12]):
  thumb=ImageOps.contain(im,(330,440));grid.paste(thumb,((j%3)*340,(j//3)*470));ImageDraw.Draw(grid).text(((j%3)*340+8,(j//3)*470+445),str(start+j+1),fill='black')
 grid.save(out/f'contact-{start+1}.png')
