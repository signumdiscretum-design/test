# brand_candidates.py — автоматизация кандидатов конкретики по кластерам
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# python brand_candidates.py --profile profile.json --passport project_passport.json --normalized avito_export_2026-12-01_normalized.json --out brand_candidates_auto.json
import json, re, argparse
from pathlib import Path
from collections import defaultdict

KNOWN_BRANDS = [
    'Siemens','Schneider Electric','Schneider','ОВЕН','ABB','Danfoss','INVT','Delta','Omron','Mitsubishi','Fanuc','Lenze','KEB','Hitachi','Toshiba','Hyundai','LS','Innovert','Веспер','Eaton','Legrand','Hager','IEK','EKF','КЭАЗ','DKC','Rittal','Phoenix Contact','Weidmuller','WAGO','IFM','SICK','Balluff','Pepperl+Fuchs','Endress+Hauser','Yokogawa','Honeywell','Emerson','Rosemount','Метран','ЭЛЕМЕР','TSS','ТСС','SDMO','Kohler','Cummins','Perkins','AKSA','Fubag','Амперос','Азимут','WEG','Grundfos','Wilo','DAB','Pedrollo','Atlas Copco','Kaeser','CompAir','ВЗЛ','Systemair','Ostberg','Soler & Palau','Korf','Lessar','Ballu','Daikin','Mitsubishi Electric','Кранбалка','ТМГ','КТП'
]
EQUIPMENT_TERMS = ['мегаомметр','осциллограф','мультиметр','ДГУ','ДЭС','АВР','КТП','ТМГ','ВРУ','частотный преобразователь','шкаф управления','кран балка','тельфер','таль','подъемник','светильник','прожектор','калорифер','вентилятор','компрессор','насос','электродвигатель']
MATERIAL_TERMS = ['муфта','кабель','провод','наконечник','гофра','лоток','автомат','контактор','реле','УЗО','дифавтомат']

CLUSTER_KIND = {
    'A1':'brands','A2':'brands','A3':'equipment','A4':'equipment','A5':'brands_or_equipment','A6':'mixed','A7':'brands_or_components','A8':'brands_or_cnc','A9':'equipment_types','A10':'brands_or_fixture_types','A11':'materials_or_equipment','A12':'brands_or_motor_types','A13':'brands','A14':'brands_or_equipment','A15':'equipment_types'
}

def norm(s): return re.sub(r'\s+',' ',str(s).lower().replace('ё','е')).strip()

def extract(text):
    t = norm(text)
    brands = [b for b in KNOWN_BRANDS if norm(b) in t]
    equip = [e for e in EQUIPMENT_TERMS if norm(e) in t]
    materials = [m for m in MATERIAL_TERMS if norm(m) in t]
    return brands, equip, materials

def cluster_match(card, cluster):
    q = norm(card.get('query') or '')
    topic = norm(cluster.get('topic',''))
    text = norm(card.get('title','')+' '+card.get('description',''))
    if q and any(norm(k) in q for k in cluster.get('queries',{})):
        return True
    # fallback: topic words overlap
    words = [w for w in re.split(r'[^а-яa-z0-9]+', topic) if len(w)>4]
    return any(w in text for w in words)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--profile',default='profile.json')
    ap.add_argument('--passport',default='project_passport.json')
    ap.add_argument('--normalized',nargs='*',default=[])
    ap.add_argument('--out',default='brand_candidates_auto.json')
    a=ap.parse_args()
    prof=json.loads(Path(a.profile).read_text(encoding='utf-8'))
    P=json.loads(Path(a.passport).read_text(encoding='utf-8'))
    cards=[]
    for p in a.normalized:
        data=json.loads(Path(p).read_text(encoding='utf-8'))
        cards.extend(data.get('cards',[]))
    scores=defaultdict(lambda: {'brands':defaultdict(int),'equipment':defaultdict(int),'materials':defaultdict(int),'cards':0})
    for cid,cl in P['clusters'].items():
        if cid=='control': continue
        for c in cards:
            if not cluster_match(c,cl): continue
            scores[cid]['cards']+=1
            brands,equip,materials=extract(c.get('title','')+' '+c.get('description','')+' '+c.get('raw',''))
            for b in brands: scores[cid]['brands'][b]+=1
            for e in equip: scores[cid]['equipment'][e]+=1
            for m in materials: scores[cid]['materials'][m]+=1
    out={'method':'collector_normalized + dictionary extraction + cluster matching','requires_user_approval':True,'clusters':{}}
    for cid,cl in P['clusters'].items():
        if cid=='control': continue
        s=scores[cid]
        kind=CLUSTER_KIND.get(cid,'mixed')
        approved=prof.get('specifics',{}).get('by_cluster',{}).get(cid)
        candidates=[]
        if approved and approved.get('approved'):
            candidates=approved.get('items',[])
            status='approved'
        else:
            pool=[]
            if kind in ('brands','brands_or_equipment','brands_or_components','brands_or_cnc','brands_or_fixture_types','brands_or_motor_types','mixed'):
                pool+=sorted(s['brands'].items(),key=lambda kv:-kv[1])
            if kind in ('equipment','equipment_types','brands_or_equipment','materials_or_equipment','mixed'):
                pool+=sorted(s['equipment'].items(),key=lambda kv:-kv[1])
            if kind in ('materials_or_equipment',):
                pool+=sorted(s['materials'].items(),key=lambda kv:-kv[1])
            candidates=[k for k,_ in pool[:3]]
            status='draft_requires_approval' if candidates else 'no_candidates'
        out['clusters'][cid]={'topic':cl['topic'],'kind':kind,'matched_cards':s['cards'],'candidates':candidates,'status':status,'scores':{k:dict(v) for k,v in s.items() if k!='cards'}}
    Path(a.out).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
    print(a.out)

if __name__=='__main__':
    main()
