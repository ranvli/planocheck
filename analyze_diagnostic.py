"""Reproduce el contraste documental del demostrador PIA-01."""
import argparse
from pathlib import Path
import json,csv,hashlib,statistics,collections
import fitz
R=Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--data-dir", type=Path, default=R / "demostrador/data")
parser.add_argument("--results-dir", type=Path, default=R / "results/controlado")
parser.add_argument("--output-dir", type=Path, default=R / "diagnostico")
args = parser.parse_args()
SRC, RESULTS, OUT = args.data_dir, args.results_dir, args.output_dir
if not SRC.is_dir() or not (RESULTS / "runs.json").is_file():
    parser.error("se requieren los paquetes del demostrador y los resultados de 45 corridas")
OUT.mkdir(parents=True, exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(name,obj): (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def csvout(name,rs):
 with (OUT/name).open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
inventory=[];relations=[];findings=[];checks=[];ocraudit=[]
for folder in sorted(SRC.iterdir()):
 if not folder.is_dir() or not (folder/'manifest.json').is_file():continue
 m=json.loads((folder/'manifest.json').read_text(encoding='utf-8'));a=json.loads((folder/'annotations.json').read_text(encoding='utf-8'));bom=list(csv.DictReader((folder/'bom.csv').open(encoding='utf-8')))
 p=fitz.open(folder/'plano.pdf');page=p[0];H=page.rect.height
 for fn,h in m['sha256'].items():assert sha(folder/fn)==h,(folder,fn)
 def content(box):
  x0,y0,x1,y1=box;return page.get_text(clip=fitz.Rect(x0,H-y1,x1,H-y0)).strip()
 for call in a['calls']:assert content(call['bbox'])==str(call['item_id']),(folder,call,content(call['bbox']))
 for row in a['internal_rows']:
  val=content(row['bbox']).splitlines();assert val==[str(row['item_id']),row['part_number'],row['description'],str(row['quantity'])],(folder,row,val)
 assert len(p)==1 and all(b['revision']=='R00' and b['assembly_id']==m['assembly_id'] and b['uom']=='ea' for b in bom)
 case=m['case_id'];rows=a['internal_rows'];calls=[c['item_id'] for c in a['calls']];internal=[r['item_id'] for r in rows];pn={r['part_number'] for r in rows};external={b['part_number'] for b in bom}
 counts=collections.Counter(internal)
 inventory.append(dict(registro='I1-'+case,fecha='2026-11-14',caso=case,ensamblaje=m['assembly_id'],revision='R00',origen='esquemático propio',variante=m['variant'],paginas=1,llamadas=len(calls),filas_internas=len(rows),filas_bom=len(bom),formato='PDF vectorial + CSV UTF-8',unidad='ea',admisibilidad='admitido para diagnóstico controlado',referencia='derivada del generador; cotejada programáticamente; revisión humana independiente pendiente',pdf_sha256=sha(folder/'plano.pdf'),bom_sha256=sha(folder/'bom.csv')))
 def add(rule,entity,evidence):findings.append(dict(registro=f'I2-{case}-{rule}',caso=case,ensamblaje=m['assembly_id'],regla=rule,entidad=str(entity),evidencia=evidence,revision='R00',estado='diagnóstico programático sobre documentos controlados; sin validación humana independiente'))
 for c in sorted(set(calls)-set(internal)):add('R1a',c,f'Llamada {c} en PDF; ítem ausente en lista interna completa.')
 for c in sorted(set(internal)-set(calls)):add('R1b',c,f'Ítem {c} en lista interna; llamada ausente en todas las vistas del esquema. Convención del control: cada ítem tiene llamada.')
 for n in sorted(pn-external):add('R2a',n,'Pieza presente en lista interna y ausente en BOM CSV del mismo ensamblaje y revisión.')
 for n in sorted(external-pn):add('R2b',n,'Pieza presente en BOM y ausente en lista interna del mismo conjunto.')
 for c,n in counts.items():
  if n>1:add('R3',c,f'Ítem {c} aparece {n} veces; filas '+','.join(str(r['row']) for r in rows if r['item_id']==c)+'.')
 for row in rows:
  matches=[b for b in bom if b['part_number']==row['part_number']]
  if len(matches)==1 and counts[row['item_id']]==1 and row['quantity']!=int(matches[0]['quantity']):add('R4',row['part_number'],f"Lista interna={row['quantity']}; BOM={matches[0]['quantity']}; unidad ea; cantidades por ensamblaje; revisión R00.")
  relations.append(dict(caso=case,ensamblaje=m['assembly_id'],fila_interna=row['row'],item_id=row['item_id'],part_number=row['part_number'],cantidad_interna=row['quantity'],cantidad_bom=matches[0]['quantity'] if len(matches)==1 else '',filas_bom=len(matches),llamada_presente=row['item_id'] in calls,clave_unica=counts[row['item_id']]==1,region_pdf=json.dumps(row['bbox'])))
 checks.append(dict(caso=case,hashes_verificados=3,llamadas_pdf_cotejadas=len(calls),filas_pdf_cotejadas=len(rows),todas_coinciden=True))
 # Audit existing OCR only. Annotation boxes are used after inference to locate evidence, never passed to OCR.
 tokens=[t for t in csv.DictReader((RESULTS/f'{case}_r1.tsv').open(encoding='utf-8'),delimiter='\t') if t['level']=='5' and t['text'].strip()]
 scale=300/72
 def regiontokens(box):
  x0,y0,x1,y1=box
  found=[]
  for t in tokens:
   x=(float(t['left'])+float(t['width'])/2)/scale;y=H-(float(t['top'])+float(t['height'])/2)/scale
   if x0<=x<=x1 and y0<=y<=y1:found.append(t['text'])
  return ' '.join(found)
 for row in rows:
  x0,y0,x1,y1=row['bbox']
  for field,left,right,expected in [('part_number',88,218,row['part_number']),('quantity',465,540,str(row['quantity']))]:
   observed=regiontokens([left,y0,right,y1]);ocraudit.append(dict(caso=case,tipo='fila',entidad=row['row'],campo=field,esperado=expected,observado=observed,coincidencia_exacta=observed==expected,criterio='centro del token en región; comparación literal; TSV r1'))
 for c in a['calls']:
  observed=regiontokens(c['bbox']);ocraudit.append(dict(caso=case,tipo='llamada',entidad=c['item_id'],campo='item_id',esperado=str(c['item_id']),observado=observed,coincidencia_exacta=observed==str(c['item_id']),criterio='centro del token en región; comparación literal; TSV r1'))
 p.close()
runs=json.loads((RESULTS/'runs.json').read_text(encoding='utf-8'));assert len(runs)==45
for r in runs:
 assert sha(SRC/r['package_id']/'plano.pdf')==r['pdf_sha256']
 assert sha(RESULTS/f"{r['package_id']}_r{r['repetition']}.tsv")==r['ocr_text_sha256']
times=[r['seconds'] for r in runs];q=statistics.quantiles(times,n=4,method='inclusive')
summary=dict(fecha='2026-11-14',paquetes=len(inventory),ensamblajes=len({x['ensamblaje'] for x in inventory}),controles=sum(x['variante']=='control' for x in inventory),variantes=sum(x['variante']!='control' for x in inventory),llamadas=sum(x['llamadas'] for x in inventory),filas_internas=sum(x['filas_internas'] for x in inventory),filas_bom=sum(x['filas_bom'] for x in inventory),hallazgos=len(findings),reglas=dict(collections.Counter(x['regla'] for x in findings)),registros_i2=len(relations),hashes_paquete_verificados=45,hashes_corrida_verificados=90,ocr_ejecuciones=45,ocr_mediana=statistics.median(times),ocr_q1=q[0],ocr_q3=q[2],ocr_iqr=q[2]-q[0],ocr_min=min(times),ocr_max=max(times),max_rss_mib=max(r['max_rss_kib'] for r in runs)/1024,annotation_independent=False)
summary['auditoria_campos']={field:{'observaciones':len(xs:=[x for x in ocraudit if x['campo']==field]),'coincidencias':sum(x['coincidencia_exacta'] for x in xs)} for field in ['part_number','quantity','item_id']}
summary['por_ensamblaje']=[]
for aid in ['A01','A02','A03']:
 rr=[r for r in runs if next(x['ensamblaje'] for x in inventory if x['caso']==r['package_id'])==aid]
 summary['por_ensamblaje'].append(dict(ensamblaje=aid,ejecuciones=len(rr),mediana_s=statistics.median(r['seconds'] for r in rr),min_s=min(r['seconds'] for r in rr),max_s=max(r['seconds'] for r in rr),rss_max_mib=max(r['max_rss_kib'] for r in rr)/1024))
csvout('I1_inventario.csv',inventory);csvout('I2_correspondencias.csv',relations);csvout('I2_hallazgos.csv',findings);csvout('auditoria_campos_ocr.csv',ocraudit);dump('comprobaciones_documentales.json',checks);dump('resumen_diagnostico.json',summary)
dump('I1_TEAMER_exclusion.json',dict(registro='I1-TEAMER-001',fuente='https://data.openei.org/submissions/8406',documento='TEAMERLUPA2 Float and Spar Fall 2023 Drawing V2.pdf',revision='0.2',paginas=1,licencia_registro='CC BY 4.0',decision='excluido como paquete de tres representaciones',motivo='PDF de cotas y masas sin lista interna de piezas',evidencia='Inspección documental previamente registrada el 14-11-2026 en la versión 2.0; no se simula una nueva descarga',archivo_original_incluido=False))
print(json.dumps(summary,ensure_ascii=False,indent=2))
