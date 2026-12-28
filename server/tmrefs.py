"""Only normalize Turkmen designations and the E/AH references mapped here."""
import re,unicodedata
CHARS=" ABCDEFGHIJKLMNOPQRSTUVWXYZÄÇŽŇÖŞÜÝ0123456789-./'№_"
INTL={'E40','E60','E121','E003','AH5','AH63','AH70','AH75','AH77','AH78'}
MAIN={'M37','A381','A388'}|{'P-'+str(i) for i in (1,3,7,9,10,15,16,17,18,20,21,25,28,35,36,37,38,39,47,50,53,89,165,167)}
def upper(s):
    return ' '.join(unicodedata.normalize('NFC',str(s or '')).upper().split()).replace('–','-').replace('—','-').replace('’',"'")

def route(raw,network=''):
    net=upper(network)
    if re.match('[A-Z]{2}:',net) and not net.startswith('TM:'):return ''
    r=re.sub(r'[\s-]','',upper(raw)).translate(str.maketrans('МАЕНР','MAEHP'))
    if r.isdigit():r={'E-ROAD':'E','E_ROAD':'E','ASIANHIGHWAY':'AH','AH':'AH'}.get(net,'')+r
    if re.fullmatch('E0*3',r):r='E003'
    if re.fullmatch('P[0-9]+',r):r='P-'+r[1:]
    return r if r in INTL or r in MAIN else ''

def shield(s):
    if s:return (2,'e') if s.startswith('E') else (3,'ah') if s.startswith('AH') else (0,'tm_main')

def routes(raw,network=''):
    if not isinstance(raw,(tuple,list,set)):raw=[raw]
    vals=sorted({r for v in raw for t in re.split('[,;/|]',str(v)) if (r:=route(t,network))},key=lambda r:(shield(r),r))
    # Shared corridors can have two E references. Reserve room for AH too.
    return sorted(vals,key=lambda r:any(shield(a)==shield(r) for a in vals[:vals.index(r)]))

def street(s):
    n=upper(re.sub(r'\s*\([0-9]{2,6}\)','',str(s or '')))
    return n if n not in ('NONE','NAN','NULL') and 2<=len(n)<=34 and re.search('[A-ZÄÇŽŇÖŞÜÝ]',n) and all(c in CHARS[:-1] for c in n) else ''

def number(s):
    n=upper(s).replace(' ','').translate(str.maketrans('АБВГДЕКМНОРСТХ','ABVGDEKMNOPSTX'))
    return n if re.fullmatch(r'[0-9]{1,5}[A-ZÄÇŽŇÖŞÜÝ]?(?:[/-][0-9]{1,4}[A-Z]?)?',n) else ''
