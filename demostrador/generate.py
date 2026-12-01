"""Demostrador documental PIA-01; no es un dataset industrial ni una evaluación de IA."""
import csv
import hashlib
import json
from copy import deepcopy
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib import colors

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'data'
STAMP = '2026-10-11'
ASSEMBLIES = [
 ('A01','Soporte pivotante',[('Base',1),('Soporte lateral',2),('Eje',1),('Arandela',2),('Tornillo',4)]),
 ('A02','Carro sobre guías',[('Base',1),('Guía',2),('Carro',1),('Tope',2),('Tornillo',4)]),
 ('A03','Mordaza esquemática',[('Base',1),('Mordaza fija',1),('Mordaza móvil',1),('Husillo',1),('Manija',1),('Tornillo',4)])
]

def dump(path, value):
 path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')

def sha(path):
 return hashlib.sha256(path.read_bytes()).hexdigest()

def draw_geometry(c, assembly):
 c.setStrokeColor(colors.black); c.setFillColor(colors.Color(.96,.97,.98)); c.setLineWidth(1)
 if assembly=='A01':
  c.rect(160,350,275,28,fill=1);c.rect(235,378,35,132,fill=1);c.rect(330,378,35,132,fill=1)
  c.line(253,455,348,455);c.circle(300,455,17,fill=1);c.circle(300,455,7)
  c.circle(285,455,20);c.circle(315,455,20)
  for x in [180,215,380,410]: c.circle(x,363,5);c.line(x-3,360,x+3,366)
  return [(190,363),(250,480),(300,455),(315,455),(410,363)]
 if assembly=='A02':
  c.rect(160,350,280,32,fill=1);c.rect(180,410,245,12,fill=1);c.rect(180,455,245,12,fill=1)
  c.rect(270,397,65,87,fill=1);c.rect(170,398,15,80,fill=1);c.rect(425,398,15,80,fill=1)
  for x in [175,220,380,432]:c.circle(x,365,5)
  return [(235,363),(215,461),(302,440),(433,438),(175,365)]
 c.rect(155,350,290,30,fill=1);c.rect(180,380,40,120,fill=1);c.rect(330,380,45,105,fill=1)
 c.line(220,420,425,420);c.line(220,427,425,427)
 for x in range(235,415,12):c.line(x,420,x+7,427)
 c.circle(430,423,12);c.line(430,400,430,448)
 for x in [170,235,395,430]:c.circle(x,365,5)
 return [(270,363),(200,475),(350,470),(280,424),(430,444),(170,365)]

def make_pdf(path, package, rows, calls):
 c=canvas.Canvas(str(path),pagesize=(612,792),invariant=1,pageCompression=1)
 c.setTitle(package['assembly_id']+' - esquema documental PIA-01');c.setAuthor('Demostrador académico del proyecto PIA-01')
 c.setFont('Helvetica-Bold',14);c.drawString(40,750,package['title'])
 c.setFont('Helvetica',10);c.drawString(40,731,'Ensamblaje: '+package['assembly_id']+' | Revisión: R00 | Cantidades por ensamblaje')
 c.drawString(40,714,'ESQUEMA ORIGINAL SIN ESCALA. No utilizar para fabricar ni dimensionar piezas.')
 targets=draw_geometry(c,package['assembly_id'])
 positions=[(120,545),(205,575),(300,575),(395,575),(490,545),(110,420)]
 regions=[]
 for call,target,xy in zip(calls,targets,positions):
  x,y=xy;c.setFillColor(colors.white);c.line(x,y-12,*target);c.circle(x,y,12,fill=1)
  c.setFillColor(colors.black);c.setFont('Helvetica',10);c.drawCentredString(x,y-3,str(call['item_id']))
  regions.append(dict(item_id=call['item_id'],bbox=[x-12,y-12,x+12,y+12],target=list(target)))
 c.setFont('Helvetica-Bold',11);c.drawString(40,306,'LISTA DE PIEZAS DEL PLANO')
 xs=[40,88,218,465,540];y=286;rowh=22
 headers=['Ítem','Número de pieza','Descripción','Cantidad']
 table_regions=[]
 for ri,row in enumerate([headers]+[[str(r['item_id']),r['part_number'],r['description'],str(r['quantity'])] for r in rows]):
  c.setFillColor(colors.Color(.91,.94,.97) if ri==0 else colors.white);c.rect(40,y-rowh,500,rowh,fill=1)
  c.setStrokeColor(colors.black)
  for x in xs:c.line(x,y,x,y-rowh)
  c.setFillColor(colors.black);c.setFont('Helvetica-Bold' if ri==0 else 'Helvetica',10)
  for j,s in enumerate(row):c.drawString(xs[j]+5,y-15,s)
  if ri:table_regions.append(dict(row=ri,**rows[ri-1],bbox=[40,y-rowh,540,y]))
  y-=rowh
 c.setFont('Helvetica',9);c.drawString(40,60,'Unidad: ea (pieza). Un mismo ítem puede designar varias unidades.')
 c.drawString(40,45,'Dibujo original controlado; no procede de documentación industrial ni de artículos revisados.')
 c.showPage();c.save()
 return dict(coordinates='PDF points; origin bottom-left; page 1',calls=regions,internal_rows=table_regions)

def infer_rules(calls, rows, bom):
 alerts=[]
 internal={r['item_id'] for r in rows}
 for c in calls:
  if c['item_id'] not in internal:alerts.append({'rule':'R1','item_id':c['item_id']})
 for item in sorted(internal):
  if sum(r['item_id']==item for r in rows)>1:alerts.append({'rule':'R3','item_id':item})
 for row in rows:
  matches=[b for b in bom if b['part_number']==row['part_number']]
  if not matches:alerts.append({'rule':'R2','part_number':row['part_number']})
  elif sum(r['item_id']==row['item_id'] for r in rows)==1 and row['quantity']!=matches[0]['quantity']:
   alerts.append({'rule':'R4','part_number':row['part_number']})
 return alerts

def main():
 OUT.mkdir(exist_ok=True);index=[];canonical=[]
 for aid,title,parts in ASSEMBLIES:
  rows=[dict(item_id=i+1,part_number=f'{aid}-P{i+1:03}',description=name,quantity=qty,uom='ea') for i,(name,qty) in enumerate(parts)]
  canonical.append(dict(assembly_id=aid,title=title,revision='R00',rows=rows))
  for vi,variant in enumerate(['control','llamada_sin_item','pieza_ausente_bom','cantidad_distinta','item_duplicado']):
   case=f'C{len(index)+1:04}';directory=OUT/case;directory.mkdir(exist_ok=True)
   internal=deepcopy(rows);bom=deepcopy(rows);calls=[{'item_id':r['item_id']} for r in rows];gold=[];delta=None
   if vi==1:
    old=calls[-1]['item_id'];calls[-1]['item_id']=99;gold=[dict(rule='R1',item_id=99)];delta=dict(artifact='drawing.call',old=old,new=99)
   elif vi==2:
    missing=bom.pop(0);gold=[dict(rule='R2',part_number=missing['part_number'])];delta=dict(artifact='external_bom',removed=missing)
   elif vi==3:
    old=bom[0]['quantity'];bom[0]['quantity']+=1;gold=[dict(rule='R4',part_number=bom[0]['part_number'])];delta=dict(artifact='external_bom.quantity',part_number=bom[0]['part_number'],old=old,new=bom[0]['quantity'])
   elif vi==4:
    internal.append(deepcopy(internal[0]));gold=[dict(rule='R3',item_id=1)];delta=dict(artifact='drawing.internal_rows',duplicated_item=1)
   package=dict(case_id=case,assembly_id=aid,revision='R00',title=title,variant=variant,created_asof=STAMP,generator='generate.py v1',scope='controlled schematic; not industrial',human_validation='pending',mutation=delta,expected_alerts=gold)
   annotations=make_pdf(directory/'plano.pdf',package,internal,calls)
   annotations.update(dict(case_id=case,assembly_id=aid,revision='R00',status='generator-derived; independent human review pending'))
   with (directory/'bom.csv').open('w',newline='',encoding='utf-8') as f:
    writer=csv.DictWriter(f,fieldnames=['assembly_id','revision','part_number','description','quantity','uom']);writer.writeheader()
    for row in bom:writer.writerow(dict(assembly_id=aid,revision='R00',**{k:v for k,v in row.items() if k!='item_id'}))
   dump(directory/'annotations.json',annotations)
   package['sha256']={name:sha(directory/name) for name in ['plano.pdf','bom.csv','annotations.json']}
   dump(directory/'manifest.json',package)
   observed=infer_rules(calls,internal,bom)
   assert observed==gold,(case,observed,gold)
   index.append(dict(case_id=case,assembly_id=aid,variant=variant,expected_alert_count=len(gold),manifest_sha256=sha(directory/'manifest.json')))
 dump(ROOT/'canonical.json',canonical)
 dump(ROOT/'index.json',dict(created_asof=STAMP,assemblies=3,packages=len(index),controls=3,mutated_packages=12,cases=index))
 dump(ROOT/'verification.json',dict(packages=15,all_required_files_present=all((OUT/x['case_id']/f).is_file() for x in index for f in ['plano.pdf','bom.csv','annotations.json','manifest.json']),rule_contract_checks=15,expected_control_alerts=0,hash_algorithm='sha256',independent_human_annotation=False,ocr_or_vlm_executed=False,prototype_metrics=None,limits=['Geometry is schematic, not certified mechanical design.','Labels derive from generation; no independent human validation.','The structural checks do not measure OCR, multimodal inference, generalization, latency, or savings.']))
 print('15 paquetes generados: 3 controles y 12 variantes; 15 contratos estructurales comprobados. Ningún OCR/VLM evaluado.')

if __name__=='__main__':main()
