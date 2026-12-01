"""Audita ocho regiones del plano abierto HDRM usando el TSV de la primera corrida."""
import argparse
from pathlib import Path
import csv,json,zipfile,xml.etree.ElementTree as E
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--bom", type=Path, required=True, help="BOM original en Excel")
parser.add_argument("--tsv", type=Path, required=True, help="TSV de la primera corrida")
parser.add_argument("--output-dir", type=Path, default=Path("results/hdrm/auditoria"))
args = parser.parse_args()
if not args.bom.is_file() or not args.tsv.is_file():
    parser.error("verifique las rutas a la BOM y al TSV")
R = args.output_dir
R.mkdir(parents=True, exist_ok=True)
ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(args.bom) as z:
 ss=[''.join(x.itertext()) for x in E.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',ns)]
 cells={}
 for c in E.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//s:c',ns):
  v=c.find('s:v',ns)
  if v is not None:cells[c.get('r')]=ss[int(v.text)] if c.get('t')=='s' else v.text
bom=[{'excel_row':r,'part_number':cells.get(f'E{r}','').strip(),'description':cells.get(f'F{r}',''),'quantity':cells.get(f'H{r}',''),'unit':cells.get(f'I{r}','')} for r in range(3,18)]
expected=[f'SP-RMH-{i:03}' for i in range(1,7)]+['TM2S-1-HMV-PCB','M2S-1-MEA']
y=[70,95,116,137,158,179,200,235,270]
tokens=[t for t in csv.DictReader(args.tsv.open(encoding='utf-8'),delimiter='\t') if t['level']=='5' and t['text'].strip()]
a=[]
for i,code in enumerate(expected):
 box=[860,y[i],970,y[i+1]];obs=[]
 for t in tokens:
  x=(float(t['left'])+float(t['width'])/2)*72/300; yy=(float(t['top'])+float(t['height'])/2)*72/300
  if box[0]<=x<=box[2] and box[1]<=yy<box[3]:obs.append(t['text'])
 raw=' '.join(obs);a.append({'item':i+1,'pdf_code':code,'region_pdf_top_left':box,'ocr_raw':raw,'literal_match':raw==code,'match_removing_spaces':raw.replace(' ','')==code,'bom_rows_exact':[b['excel_row'] for b in bom if b['part_number']==code]})
for name,rows in [('I2_HDRM_codes.csv',a),('BOM_normalized.csv',bom)]:
 with (R/name).open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
out={'audit':a,'bom':bom,'literal_matches':sum(x['literal_match'] for x in a),'matches_removing_spaces':sum(x['match_removing_spaces'] for x in a),'notes':'Reference regions selected from the original vector PDF after inference with AI assistance, not independent human annotation. No numeric callout accuracy or automatic region detection evaluated. Removing spaces is a post hoc diagnostic normalization, not a tuned/evaluated model.'}
(R/'audit_hdrm.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(out,ensure_ascii=False))
