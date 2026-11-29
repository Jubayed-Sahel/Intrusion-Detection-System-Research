from pathlib import Path
from copy import deepcopy
import re, zipfile, hashlib, json
from io import BytesIO
from lxml import etree
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
TMP=ROOT/'tmp/final_report'
TMP.mkdir(parents=True,exist_ok=True)
REF=ROOT/'tools/final_report/template.docx'
OUT=ROOT/'output/report/CSE498R_Final_Report.docx'
TITLE='How Traffic Sources and Feature Masking Shape Explainable Intrusion Detection'
STUDENTS=[('Jubayed Ahmed Sahel','2221173042'),('Nafiul Alam Chowdhury','2231774642'),('Shadman Shihab','2231639642')]
DATE='30 November 2026'
tex=(ROOT/'paper/journal/main.tex').read_text(encoding='utf-8')
d=Document(REF)
logo=deepcopy(d.paragraphs[0]._p)
frontsect=deepcopy(d.sections[0]._sectPr)
bodysect=deepcopy(d.sections[1]._sectPr)
for e in list(d._element.body): d._element.body.remove(e)
d._element.body.append(bodysect)
captions=[]
list_slots=[]
table_map={}
tables=re.findall(r'\\begin\{table\}.*?\\end\{table\}',tex,re.S)
result_n=0
for i,t in enumerate(tables):
 label=re.search(r'\\label\{([^}]+)\}',t)[1]
 if i==0: num='3.2'
 else: result_n+=1; num=f'4.{result_n}'
 table_map[label]=num
roman=['I','II','III','IV','V','VI','VII','VIII','IX','X','XI','XII','XIII','XIV','XV']

def plain(s):
 s=re.sub(r'\\cite\{([^}]+)\}',lambda m:'['+', '.join(k.replace('ref','') for k in m[1].split(','))+']',s)
 s=re.sub(r'\\ref\{([^}]+)\}',lambda m:table_map.get(m[1],{'fig:paired1':'4.1','fig:paired2':'4.2','eq:deletion':'3.1'}.get(m[1],m[1])),s)
 s=re.sub(r'\\href\{([^}]+)\}\{([^}]+)\}',lambda m:m[2]+' ('+m[1]+')',s)
 s=re.sub(r'\\(?:label)\{[^}]+\}','',s)
 for _ in range(5):
  s=re.sub(r'\\(?:textbf|textit|emph|textsubscript|textsuperscript|ensuremath|texttt|mathrm)\{([^{}]*)\}',r'\1',s)
 s=s.replace(r'{\o}','ø').replace(r'\~a','ã').replace(r'\c{s}','ş').replace(r'\~{o}','õ').replace(r"\'{i}",'í')
 s=re.sub(r'\\c\{c\}','ç',s);s=re.sub(r'\\~\{a\}','ã',s)
 s=s.replace(r'\%', '%').replace(r'\_', '_').replace(r'\&','&').replace(r'\{','{').replace(r'\}','}')
 s=s.replace(r'\times','×').replace(r'\pm','±').replace(r'\infty','infinity').replace(r'\textgreater','>').replace(r'\textless','<')
 s=s.replace('~',' ').replace('--','–').replace('``','“').replace("''",'”')
 s=re.sub(r'\\(?:smallskip|centering|footnotesize|midrule|toprule|bottomrule)\b','',s)
 s=s.replace(r'\par',' ').replace('$','')
 for idx,r in reversed(list(enumerate(roman,1))): s=re.sub(r'\bTable '+r+r'\b','Table '+('3.2' if idx==1 else f'4.{idx-1}'),s)
 s=s.replace('Figs. 1 and 2','Figures 4.1 and 4.2').replace('Fig. 1','Figure 4.1').replace('Fig. 2','Figure 4.2')
 return re.sub(r'\s+',' ',s).strip()

def p(text='',style=None,align=None,size=None,bold=False,after=None):
 q=d.add_paragraph(style=style)
 if align is not None: q.alignment=align
 q.paragraph_format.widow_control=True
 if after is not None:q.paragraph_format.space_after=Pt(after)
 r=q.add_run(text);r.font.color.rgb=RGBColor(0,0,0)
 if size:r.font.size=Pt(size)
 if bold:r.bold=True
 return q

def heading(text,level=1,first=False):
 q=p(text,f'Heading {level}')
 q.paragraph_format.keep_with_next=True
 q.paragraph_format.space_after=Pt(12 if level==1 else 6)
 if level>1:q.paragraph_format.space_before=Pt(12)
 if first:q.paragraph_format.page_break_before=False
 return q

def center(text,size=14,bold=False,after=8):
 q=p(text,align=WD_ALIGN_PARAGRAPH.CENTER,size=size,bold=bold,after=after)
 q.paragraph_format.line_spacing=1
 return q

def field(code,text=''):
 q=p();list_slots.append((q,code))

def caption(text,kind):
 q=p(text,'Caption',WD_ALIGN_PARAGRAPH.CENTER,10)
 q.paragraph_format.keep_with_next=kind=='Table'
 q.paragraph_format.line_spacing=1
 captions.append((kind,text))
 return q

def table(headers,rows,widths=None):
 t=d.add_table(rows=1,cols=len(headers));t.autofit=False
 widths=widths or [6.5/len(headers)]*len(headers)
 for c,w in zip(t.columns,widths):c.width=Inches(w)
 for c,h in zip(t.rows[0].cells,headers):c.text=h
 for row in rows:
  cells=t.add_row().cells
  for c,v in zip(cells,row):c.text=str(v)
 pr=t._tbl.tblPr
 borders=OxmlElement('w:tblBorders')
 for side in ['top','left','bottom','right','insideH','insideV']:
  x=OxmlElement('w:'+side);x.set(qn('w:val'),'single');x.set(qn('w:sz'),'4');x.set(qn('w:color'),'D9D9D9');borders.append(x)
 pr.append(borders)
 for ri,row in enumerate(t.rows):
  trpr=row._tr.get_or_add_trPr(); trpr.append(OxmlElement('w:cantSplit'))
  if ri==0:trpr.append(OxmlElement('w:tblHeader'))
  for ci,c in enumerate(row.cells):
   c.width=Inches(widths[ci]);tcpr=c._tc.get_or_add_tcPr()
   sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E7E6E6' if ri==0 else 'FFFFFF');tcpr.append(sh)
   mar=OxmlElement('w:tcMar')
   for side in ['top','left','bottom','right']:
    el=OxmlElement('w:'+side);el.set(qn('w:w'),'85');el.set(qn('w:type'),'dxa');mar.append(el)
   tcpr.append(mar)
   for q in c.paragraphs:
    q.paragraph_format.line_spacing=1;q.paragraph_format.space_after=Pt(3);q.paragraph_format.space_before=Pt(3)
    q.alignment=WD_ALIGN_PARAGRAPH.LEFT if ci==0 or len(headers)==4 and headers[0]=='Tool' else WD_ALIGN_PARAGRAPH.CENTER
    for r in q.runs:r.font.size=Pt(10);r.font.color.rgb=RGBColor(0,0,0);r.bold=ri==0
 p('',after=2)
 return t

def image(path,width=6.2):
 q=p(align=WD_ALIGN_PARAGRAPH.CENTER);q.paragraph_format.line_spacing=1;q.paragraph_format.keep_with_next=True
 q.add_run().add_picture(str(path),width=Inches(width))

def workflow():
 im=Image.new('RGB',(1560,1340),'white');draw=ImageDraw.Draw(im)
 font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',30)
 def box(x,y,w,h,txt):
  draw.rectangle((x,y,x+w,y+h),outline='black',width=3)
  lines=txt.split('\n'); yy=y+(h-len(lines)*36)//2
  for line in lines:
   length=draw.textlength(line,font=font);draw.text((x+(w-length)/2,yy),line,font=font,fill='black');yy+=36
 def arrow(x,y,x2,y2):
  draw.line((x,y,x2,y2),fill='black',width=3)
  draw.polygon([(x2,y2),(x2-9,y2-17),(x2+9,y2-17)],fill='black')
 for y,txt in [(20,'Official GeNIS and Gotham data\nSource verification and recorded provenance'),(185,'Connection groups and frozen train test split\nPreprocessing fitted on training rows only'),(350,'Random Forest and XGBoost\nBinary and multiclass prediction')]:
  box(300,y,960,120,txt)
 arrow(780,140,780,185);arrow(780,305,780,350)
 draw.line((780,470,780,505),fill='black',width=3);draw.line((380,505,1180,505),fill='black',width=3)
 arrow(380,505,380,550);arrow(1180,505,1180,550)
 box(30,550,700,170,'Detector validation\nOriginal split and simple baselines\nEntire source holdouts and group purging')
 box(830,550,700,170,'Explanation validation\nTreeSHAP and LIME on matched records\nTop random and bottom feature rankings')
 arrow(380,720,380,780);arrow(1180,720,1180,780)
 box(30,780,700,170,'Transfer stress tests\nUncapped files and training size\nReduced feature OCPP and PDMFC tests')
 box(830,780,700,170,'Deletion fidelity and sensitivity\nReplace 1 3 5 or 10 features\nVary replacements and LIME settings')
 arrow(380,950,380,1010);arrow(1180,950,1180,1010)
 box(30,1010,700,150,'Report false alarms and missed attacks\nState transfer limits')
 box(830,1010,700,150,'Average within connection groups\nPaired comparisons and uncertainty')
 draw.line((380,1160,380,1210),fill='black',width=3);draw.line((1180,1160,1180,1210),fill='black',width=3);draw.line((380,1210,1180,1210),fill='black',width=3)
 draw.text((350,1250),'Detector transfer and explanation fidelity are separate claims',font=font,fill='black')
 path=TMP/'workflow.png';im.save(path);return path

def render_tex_table(block):
 label=re.search(r'\\label\{([^}]+)\}',block)[1]
 cap=re.search(r'\\caption\{([^}]+)\}',block)[1]
 content=block.split(r'\toprule',1)[1].split(r'\bottomrule',1)[0]
 content=content.replace(r'\midrule','')
 records=[]
 for row in re.split(r'\\\\',content):
  vals=[plain(c) for c in re.split(r'(?<!\\)&',row.strip())]
  if any(vals):records.append(vals)
 assert all(len(row)==len(records[0]) for row in records), (label,records)
 caption('Table '+table_map[label]+' '+plain(cap),'Table')
 cols=len(records[0]);widths=[6.5/cols]*cols
 if cols>=4:widths=[1.8]+[(6.5-1.8)/(cols-1)]*(cols-1)
 table(records[0],records[1:],widths)

def parse_body(text,chapter,start=0):
 counter=start
 pattern=r'(\\begin\{table\}.*?\\end\{table\}|\\begin\{figure\}.*?\\end\{figure\}|\\begin\{equation\}.*?\\end\{equation\}|\\subsection\{[^}]+\})'
 for item in re.split(pattern,text,flags=re.S):
  if not item.strip():continue
  if item.startswith(r'\subsection'):
   counter+=1;heading(f'{chapter}.{counter} '+plain(re.search(r'\\subsection\{([^}]+)\}',item)[1]),2)
  elif item.startswith(r'\begin{table}'):
   render_tex_table(item)
  elif item.startswith(r'\begin{figure}'):
   filename=re.search(r'\\includegraphics[^\{]*\{([^}]+)\}',item)[1]
   n=1 if filename.endswith('paired-1.pdf') else 2
   path=TMP/f'paired-{n}.png';doc=pdfium.PdfDocument(ROOT/'paper/journal'/filename);doc[0].render(scale=3).to_pil().save(path)
   image(path,4.4)
   caption(f'Figure 4.{n} '+('GeNIS' if n==1 else 'Gotham')+' paired connection group probability drop differences','Figure')
   p('Bars show pointwise 95 percent bootstrap intervals. Positive differences favor TreeSHAP under median/mode replacement; the plots do not measure external explanation fidelity.',size=10)
  elif item.startswith(r'\begin{equation}'):
   q=p('D(x, r) = [D₁(x, r) + D₃(x, r) + D₅(x, r) + D₁₀(x, r)] / 4        (3.1)',align=WD_ALIGN_PARAGRAPH.CENTER)
  else:
   for para in re.split(r'\n\s*\n',item.strip()):
    content=plain(para)
    if content:p(content)
 return counter

# Cover reuses the reference's university image and page system.
d._element.body.insert(0,logo)
center('Department of Electrical and Computer Engineering',14,True)
center('North South University',14,True,22)
center('Directed Research',20,True,12)
q=center(TITLE,20,True,26);q.style=d.styles['Title']
for name,sid in STUDENTS:center(name+'    ID '+sid,14,True,10)
center('CSE498R Final Research Report',12,False,22)
center('Faculty Advisor',14,True)
center('Rifat Ahmed Hassan',14,True)
center('Lecturer',14)
center('Department of Electrical and Computer Engineering',12)
center('Fall 2026',14,True,10)
center(DATE,12)

heading('LETTER OF TRANSMITTAL')
p(DATE)
p('To\nProfessor Dr. Mohammad Abdul Matin\nProfessor and Chair\nDepartment of Electrical and Computer Engineering\nNorth South University\nDhaka Bangladesh',align=WD_ALIGN_PARAGRAPH.LEFT)
p('Subject: Submission of CSE498R directed research report',bold=True)
p('Dear Sir,')
p('We submit our directed research report titled “'+TITLE+'” for CSE498R in Fall 2026 as part of our Bachelor of Science in Computer Science and Engineering program. The research was supervised by Rifat Ahmed Hassan, Lecturer in the Department of Electrical and Computer Engineering at North South University.')
p('The report examines how traffic-source separation and feature-replacement rules affect intrusion detection and its explanations. It presents the data preparation, implementation, quantitative experiments, controls, limitations and reproducibility records of our completed study. We respectfully submit the report for your assessment.')
p('Sincerely yours,')
for name,sid in STUDENTS:
 p('Signature ____________________    Date ____________________',after=2,size=11)
 p(name+'    ID '+sid,after=8,size=11)

heading('APPROVAL')
p('This directed research report titled “'+TITLE+'” has been submitted by '+', '.join(f'{n} (ID {i})' for n,i in STUDENTS)+' to the Department of Electrical and Computer Engineering, North South University, for assessment toward the requirements of CSE498R. The work was carried out under the supervision of Rifat Ahmed Hassan. Approval is recorded by the signatures below.')
center('Supervisor Signature',12,True,22)
center('________________________________    Date __________________',12,False,10)
center('Rifat Ahmed Hassan',12,True)
center('Lecturer',12)
center('Department of Electrical and Computer Engineering',12)
center('North South University Dhaka Bangladesh',12,False,28)
center('Chairman Signature',12,True,22)
center('________________________________    Date __________________',12,False,10)
center('Professor Dr. Mohammad Abdul Matin',12,True)
center('Professor and Chair',12)
center('Department of Electrical and Computer Engineering',12)
center('North South University Dhaka Bangladesh',12)

heading('DECLARATION')
p('We submit this report as the record of our CSE498R directed research. The report identifies the published datasets, established algorithms, external literature and software used in the study. Results are distinguished from interpretation, and the limitations of the experiments are stated explicitly.')
p('AI assistance disclosure: OpenAI Codex assisted with source acquisition tooling, data auditing, experiment orchestration and manuscript drafting. The authors are responsible for checking the report, its references and its scientific claims before signing and submitting it.')
p('The project code, evidence and earlier research drafts have been made publicly available in the project repository. By signing below, we affirm responsibility for the final submitted report and the proper acknowledgment of work by others.')
p('Student names and signatures',bold=True)
for name,sid in STUDENTS:
 p(name+'    ID '+sid)
 p('Signature ____________________    Date ____________________',after=18)

heading('ACKNOWLEDGEMENTS')
p('We acknowledge Rifat Ahmed Hassan, Lecturer in the Department of Electrical and Computer Engineering at North South University, for supervising this directed research. We thank the department for the academic setting in which this project was undertaken.')
p('We acknowledge the creators of the GeNIS, Gotham, OCPP and PDMFC datasets for making their releases available for research. We also acknowledge the authors and maintainers of the machine learning, explanation and scientific Python tools used in our experiments. Their contributions are cited in the report and recorded in the reproducibility materials.')

heading('ABSTRACT')
p('Machine learning intrusion detectors can produce strong test results without transferring reliably to unseen traffic sources. Their explanations can also appear effective under one feature replacement rule and become less convincing under another. This research audits random forest and gradient boosted tree detectors on two published enterprise and connected device traffic datasets. We compare two established explanation methods on matched test records, replace ranked features, measure changes in predicted class probability and aggregate results by connection. We then vary the replacement distribution, explanation sampling settings and number of replaced features. Separate experiments hold out entire traffic sources, evaluate complete source files, increase training size and test reduced feature classifiers on independent captures. The primary explanation comparison favors the tree based attribution method in eight settings with three training seeds each, but eight of ninety six individual budget contrasts have negative mean differences. Alternative donor based replacement substantially reduces the measured advantage on the enterprise dataset. Connection group purging disproportionately removes benign records, so training size findings are conditional on severely imbalanced training pools. Uncapped source evaluation covers approximately thirty eight million eligible records and exposes substantial missed attack counts in an unseen scenario. Independent protocol matched tests reveal that reduced feature models flag almost all benign traffic in the tested transmission control protocol cohorts. The study demonstrates that detector transfer and explanation fidelity require separate evidence. Its contribution is a traceable experimental audit with matched comparisons, simple controls, explicit error counts and carefully bounded conclusions.')

heading('TABLE OF CONTENTS');field('TOC \\o "1-2" \\h \\z \\u','Contents update when opened in Word')
heading('LIST OF FIGURES');field('TOC \\f F \\h \\z','Figure list updates when opened in Word')
heading('LIST OF TABLES');field('TOC \\f T \\h \\z','Table list updates when opened in Word')
sectp=p();sectp._p.get_or_add_pPr().append(frontsect)

sections={}
for m in re.finditer(r'\\section\{([^}]+)\}(.*?)(?=\\section\*?\{|\\begin\{thebibliography\}|\\end\{document\})',tex,re.S): sections[m[1]]=m[2]
heading('Chapter 1 Introduction',first=True)
heading('1.1 Background and Motivation',2)
p('Network intrusion detection uses traffic measurements to identify potentially malicious activity. In supervised detection, a model learns relationships between recorded predictors and dataset labels. A strong score on held-out rows is useful evidence, but the practical question is whether the model will still distinguish attacks from normal traffic when the traffic source changes. Ports, protocol fields and recurring testbed patterns can correlate with labels without uniquely identifying malicious behavior [21], [22].')
p('Explanations address another question: which measured predictors influenced a particular model output? TreeSHAP and LIME can rank features for individual predictions [7]–[9]. A convincing ranking can help inspect model behavior, including an incorrect decision. It does not by itself verify the prediction or establish a real-world cause. Evaluation therefore needs to distinguish classification performance, explanation fidelity and human usefulness.')
p('Feature removal offers an observable test of a ranking. We replace features that an explanation calls important and measure the resulting probability change in the same fitted model. However, the model still requires a complete input. Replacement values are part of the intervention and can generate combinations unlike observed traffic. This motivates testing several replacement schemes and preserving weak or contradictory outcomes instead of selecting only favorable settings [26]–[28], [33].')
parse_body(sections['Introduction'],1,1)
heading('1.2 Purpose and Goal of the Project',2)
p('The project aims to determine how evaluation choices shape conclusions about explainable intrusion detection. Its objectives are to prepare traceable source data without connection-group overlap; compare established detectors against simple baselines; evaluate matched explanations with random and bottom-ranked controls; test replacement and surrogate-fitting sensitivity; and stress detector transfer using entire held-out sources and independent captures.')
p('The novelty is the combined empirical audit on GeNIS and Gotham, with portable evidence linking source preparation, predictions, explanation rankings and uncertainty calculations. We do not introduce a new detector, a new explanation algorithm or a human-analyst evaluation. Follow-up studies are identified as post-hoc investigations of previously inspected data.')
heading('1.3 Organization of the Report',2)
p('Chapter 2 reviews explanation methods, intrusion detection evaluation and removal-based validation. Chapter 3 describes the system design, datasets, software, preparation, models, explanations and statistical procedures. Chapter 4 presents predictive results, explanation comparisons, sensitivity studies and source-transfer diagnostics. Chapter 5 summarizes the findings, limitations and future improvements. The references identify the literature and releases used, and Appendix A provides a reproducibility guide.')

heading('Chapter 2 Research Literature Review')
heading('2.1 Existing Research and Limitations',2)
parse_body(sections['Related work'],2)
heading('2.2 Research Gap and Study Position',2)
p('The literature shows that explanation quality has several dimensions and that perturbation scores depend on the tested distribution. Published results cannot be ranked directly against our endpoint without matching models, records, interventions and sampling conditions.')
p('We therefore match detectors and records between explainers, aggregate repeated observations by connection and vary replacement rules. Source holdouts and independent-capture protocol controls examine separate detector failures. This audit investigates specific mechanisms without claiming general superiority over prior systems.')

heading('Chapter 3 Methodology')
heading('3.1 System Design',2)
p('Figure 3.1 shows the two validation paths. The first evaluates the detector against labels. The second evaluates how an explanation ranking changes the fixed detector under feature replacement. Both paths use recorded source provenance and training-only preprocessing, but their endpoints and conclusions remain separate.')
image(workflow(),6.3);caption('Figure 3.1 End to end research workflow and separate validation paths','Figure')
heading('3.2 Hardware and Software Components',2)
p('The implementation uses Python and scientific computing libraries for tabular data, tree ensembles, explanation generation, statistics and plotting. Package versions are frozen in requirements.txt and run manifests. The experiments were executed locally; hardware specifications and isolated throughput were not established as research outcomes. Concurrent preparation and experiment jobs mean the saved explanation timings should be interpreted descriptively.')
caption('Table 3.1 Software components and selection rationale','Table')
table(['Tool','Function','Comparable option','Reason for selection'],[
 ['Python 3.12.14','Experiment orchestration','R','Shared ecosystem for models and explainers'],
 ['pandas 2.2.3 and NumPy 2.2.6','Data frames and numeric arrays','Polars','Deterministic preparation and artifact handling'],
 ['scikit learn 1.6.1','Random Forest and grouped splitting','Other tree libraries','Common fitted pipeline and metrics interface'],
 ['XGBoost 3.0.2','Gradient boosted trees','LightGBM','Established second ensemble family'],
 ['SHAP 0.47.2','TreeSHAP attributions','Other attribution libraries','Tree specific explanation implementation'],
 ['LIME 0.2.0.1','Local surrogate explanations','Other local surrogates','Direct comparison with TreeSHAP rankings'],
 ['SciPy 1.15.3','Statistical calculations','R statistics packages','Paired tests and exact binomial procedures'],
 ['Matplotlib 3.10.3','Figures','Other plotting libraries','Reproducible plots from saved tables'],
 ['Git and JSON manifests','Versioning and provenance','Manual file archives','Traceability and replay checks']
 ],[1.5,1.7,1.3,2.0])
heading('3.3 Hardware and Software Implementation',2)
p('The implementation is organized as acquisition and preparation modules, shared model and explanation functions, experiment runners, verification scripts and manuscript generators. Input metadata identify source membership and connection groups but are excluded from model predictors. Fitted preprocessing and models are retained locally; portable predictions, summaries, manifests and source snapshots support evidence replay without distributing raw datasets or serialized models.')
count=parse_body(sections['Source provenance and data preparation'],3,3)
heading(f'3.{count+1} Explanation Methods and Evaluation Scope',2)
parse_body(sections['Explanation methods and evaluation scope'],3)
count+=1
count=parse_body(sections['Experimental protocol'],3,count)
heading(f'3.{count+1} Interpreting a Probability Drop',2)
p('For illustration only, suppose a detector assigns attack probability 0.95 to a record. Replacing the top three features ranked by one explainer reduces it to 0.40, while independently replacing the other explainer’s top three reduces it to 0.70. The drops are 0.55 and 0.25. The first ranking scores higher under this intervention because its selected features affect the model more strongly. These numbers are illustrative, not measured results. The detector is not retrained and the altered record is not assumed to be a valid real network connection.')
p('The measured endpoint targets the originally predicted class. A lower probability does not necessarily imply a corrected prediction, and explanations of incorrect predictions are retained. Negative drops are possible when replacing a feature increases the original class probability. A positive TreeSHAP-minus-LIME contrast means the former produces the larger drop under the same declared intervention; it is not an improvement in detector accuracy.')
heading(f'3.{count+2} Reproducibility and Reporting',2)
parse_body(sections['Reproducibility and reporting status'],3)

heading('Chapter 4 Experiments Results Analysis and Discussion')
p('This chapter reports the frozen primary experiment and the subsequent sensitivity and transfer studies. Tables and figures retain unfavorable as well as favorable findings. Results from different replacement schemes, data splits and independent captures address different questions and should not be pooled into a single overall performance score.')
count=parse_body(sections['Results'],4)
heading(f'4.{count+1} Discussion and Threats to Validity',2)
parse_body(sections['Discussion and threats to validity'],4)

heading('Chapter 5 Conclusions')
heading('5.1 Summary',2)
parse_body(sections['Conclusion'],5)
p('The project delivers a traceable evaluation pipeline, 40 primary predictive fits, eight primary explanation settings with three seeds each, source-holdout stress tests and supplementary sensitivity analyses. Under median/mode replacement, the primary four-budget endpoint favors TreeSHAP in all 24 contexts. Separating budgets retains 88 positive and eight negative mean contrasts. The result supports a conditional ranking comparison and does not establish an unconditional winner.')
p('The detector experiments show why transfer controls are necessary. Near-perfect original-split performance can coexist with large missed-attack counts on held-out sources. Reduced-feature classifiers also falsely flag almost all benign TCP flows in the two tested independent captures. These training-size comparisons are conditional on heavily benign-depleted eligible pools; they do not isolate a universal effect of adding data.')
p('The audit follow-up reports benign counts for every training fold, the label asymmetry of the capped purge and the sparse error coverage of all explanation cohorts. Exact raw-field comparisons find 40,259 shared complete records in each pair of GeNIS scenarios 3 to 5, about 4.9 percent of each file. Equal file sizes do not establish near-total duplication, and exact differences do not establish independent generation. The original grouping and fitted models were retained.')
heading('5.2 Limitations',2)
p('The primary experiments use one frozen group split in two controlled testbeds. Training seeds reuse the same test partition; they do not sample new networks. Diagnostic explanation records are selected for class and error coverage rather than operational prevalence. Connections may share higher-level campaign or source dependencies. Unknown Gotham labels are excluded, and a class without test support is not covered by the headline macro-F1.')
p('Deletion fidelity depends on synthetic replacements and does not guarantee physical traffic validity or causal attack relevance. Absolute feature budgets remove different fractions of the two datasets. External experiments validate only reduced-feature binary detector behavior on the stated captures; external explanation fidelity remains untested. Capture-level replication is limited, the complete Gotham archive checksum remains unverified, and timing measurements are not isolated service benchmarks. No human-analyst study, live deployment or production workload evaluation was conducted.')
heading('5.3 Future Improvement',2)
p('Future work should prospectively define comparisons on multiple independently repeated captures, including benign traffic matched to attack protocols and relevant services. Evaluation should retain full false-positive and false-negative counts under natural class prevalence and report capture-level variability. New studies should separate traffic-source effects from training-size and class-mix changes where the design permits.')
p('Explanation work should compare interventions that better preserve protocol and feature dependencies, evaluate equal fractions of removed predictors, and test sensitivity on independent traffic. A human-analyst study would be required to establish whether explanations improve decisions, response time or confidence calibration. Throughput and alert-workload claims require isolated measurement and a specified deployment setting.')

heading('References')
for key,entry in re.findall(r'\\bibitem\{(ref\d+)\}\s*(.*?)(?=\\bibitem|\\end\{thebibliography\})',tex,re.S):
 q=p('['+key[3:]+'] '+plain(entry),size=10)
 q.paragraph_format.line_spacing=1;q.paragraph_format.space_after=Pt(8)
 q.paragraph_format.left_indent=Inches(.3);q.paragraph_format.first_line_indent=Inches(-.3)

heading('Appendix A Reproducibility Guide')
heading('A.1 Source and Evidence Locations',2)
p('Project repository: https://github.com/Jubayed-Sahel/Intrusion-Detection-System-Research. The current evidence is organized under outputs/recent2025 for the main study; outputs/source_holdout_20261108 for source separation; outputs/extended_validation_20261108 for uncapped and independent-capture work; outputs/training_scale for training-size sensitivity; outputs/independent_tcp for protocol-matched external checks; and outputs/masking_budget_20261129 for the 96 budget-specific contrasts.')
p('The source releases are GeNIS at https://zenodo.org/records/14919237, Gotham at https://zenodo.org/records/14502760, the OCPP release and its mirror identified in reference [37], and PDMFC v1 in reference [39]. Consult the acquisition records before rerunning. Primary and supplementary manifests retain their separate checksum scopes and should not be interpreted as independent retraining.')
heading('A.2 Local Verification',2)
p('From an environment matching requirements.txt, run python -m unittest discover -s tests, followed by python verify_research_closeout.py. With the official source inputs present, python verify_research_closeout.py --verify-raw additionally rehashes consumed source files. Run python run_masking_budget.py --verify to reconstruct the individual-budget summaries from frozen fidelity records. These checks replay recorded evidence; they do not independently retrain all experiments.')
heading('A.3 Institutional Details',2)
p('The chair details were checked against North South University’s official executive leadership listing and ECE chair page on 29 November 2026: https://northsouth.edu/about/executive-leaders.html and https://ece.northsouth.edu/about-us/message-from-chair/. The faculty advisor’s designation is listed at https://ece.northsouth.edu/people/mr-rifat-ahmed-hassan/.')

# Keep source package parts byte-for-byte except document content, added image relationships,
# content types and settings required for field updates. This retains template styles and chrome.
# A static contents list avoids Word's hanging field-refresh path in this host.
# Page values are populated from a native Word PDF and checked by a second render.
pagefile=TMP/'pages.json'
if not pagefile.exists():
 pagefile=ROOT/'tools/final_report/pagination.json'
pages=json.loads(pagefile.read_text()) if pagefile.exists() else {}
for slot,code in list_slots:
 if '\\f F' in code: entries=[(text,0) for kind,text in captions if kind=='Figure']
 elif '\\f T' in code: entries=[(text,0) for kind,text in captions if kind=='Table']
 else: entries=[(q.text,1 if q.style.name=='Heading 2' else 0) for q in d.paragraphs if q.style.name in ('Heading 1','Heading 2') and q.text not in ('TABLE OF CONTENTS','LIST OF FIGURES','LIST OF TABLES')]
 for text,indent in entries:
  q=d.add_paragraph();slot._p.addprevious(q._p)
  q.paragraph_format.line_spacing=1;q.paragraph_format.space_after=Pt(5)
  q.paragraph_format.left_indent=Inches(.18 if indent else 0)
  q.paragraph_format.tab_stops.add_tab_stop(Inches(6.5),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
  r=q.add_run(text+'\t'+pages.get(text,''));r.font.size=Pt(11);r.font.color.rgb=RGBColor(0,0,0)
 slot._p.getparent().remove(slot._p)
# Number report citations by first appearance after adapting the journal into chapters.
reference_paragraphs={}
inside_refs=False
for q in d.paragraphs:
 if q.text=='References':inside_refs=True;continue
 if q.text.startswith('Appendix A'):inside_refs=False
 if inside_refs:
  m=re.match(r'^\[(\d+)\] ',q.text)
  if m:reference_paragraphs[int(m[1])]=q
order=[]
citere=re.compile(r'\[(\d+(?:\s*,\s*\d+)*)\]')
for q in d.paragraphs:
 if any(q._p is ref._p for ref in reference_paragraphs.values()):continue
 text=re.sub(r'\[(\d+)\][–-]\[(\d+)\]',lambda m:'['+', '.join(str(i) for i in range(int(m[1]),int(m[2])+1))+']',q.text)
 for m in citere.finditer(text):
  for n in map(int,m[1].split(',')):
   if n in reference_paragraphs and n not in order:order.append(n)
assert set(order)==set(reference_paragraphs),set(reference_paragraphs)-set(order)
mapping={old:new for new,old in enumerate(order,1)}
def set_text_keep_format(q,text):
 rp=deepcopy(q.runs[0]._r.rPr) if q.runs and q.runs[0]._r.rPr is not None else None
 q.text=text
 if rp is not None:q.runs[0]._r.insert(0,rp)
for q in d.paragraphs:
 if any(q._p is ref._p for ref in reference_paragraphs.values()):continue
 text=re.sub(r'\[(\d+)\][–-]\[(\d+)\]',lambda m:'['+', '.join(str(i) for i in range(int(m[1]),int(m[2])+1))+']',q.text)
 text=citere.sub(lambda m:'['+', '.join(str(mapping[int(n)]) for n in m[1].split(','))+']',text)
 if text!=q.text:set_text_keep_format(q,text)
anchor=next(q._p for q in d.paragraphs if q.text=='References')
for old in order:
 q=reference_paragraphs[old]
 set_text_keep_format(q,re.sub(r'^\[\d+\]',f'[{mapping[old]}]',q.text))
 anchor.addnext(q._p);anchor=q._p
(TMP/'citation_mapping.json').write_text(json.dumps(mapping,indent=2))
settings=d.settings.element
for el in list(settings.findall(qn('w:updateFields'))):settings.remove(el)
buf=BytesIO();d.save(buf)
with zipfile.ZipFile(REF) as source,zipfile.ZipFile(BytesIO(buf.getvalue())) as generated:
 names=set(source.namelist());editable={'word/document.xml','word/_rels/document.xml.rels','[Content_Types].xml','word/settings.xml'}
 OUT.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED) as dest:
  for name in source.namelist():dest.writestr(name,generated.read(name) if name in editable else source.read(name))
  for name in generated.namelist():
   if name not in names:dest.writestr(name,generated.read(name))
 preserved=[n for n in source.namelist() if n not in editable]
 with zipfile.ZipFile(OUT) as final:
  assert all(source.read(n)==final.read(n) for n in preserved)
audit=dict(template_sha256=hashlib.sha256(REF.read_bytes()).hexdigest(),preserved_parts=preserved,changed_parts=sorted(editable),tables=len(d.tables),figures=len(d.inline_shapes),paragraphs=len(d.paragraphs),captions=captions)
(TMP/'build_audit.json').write_text(json.dumps(audit,indent=2))
print(OUT);print('Tables',len(d.tables),'Figures',len(d.inline_shapes),'Words',sum(len(p.text.split()) for p in d.paragraphs))
