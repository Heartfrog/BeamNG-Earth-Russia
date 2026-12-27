"""Tajik route designations and plaque alphabet."""
import re,unicodedata
from kgrefs import upper
INTL={'E006','E008','E009','E60','E123','AH7','AH65','AH66'}
CHARS=' АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯҒӢҚӮҲҶ0123456789-./_'

def route(raw,network=''):
    net=upper(network)
    if re.match('[A-Z]{2}:',net) and not net.startswith('TJ:'):return ''
    r=re.sub(r'[\s–—-]','',upper(raw)).replace('Е','E').replace('АН','AH')
    if r.isdigit():
        r={'E-ROAD':'E','E_ROAD':'E','AH':'AH','ASIANHIGHWAY':'AH','TJ:INTERNATIONAL':'RB','TJ:REPUBLICAN':'RJ'}.get(net,'')+r
    if re.fullmatch(r'E0*[689]',r):r='E%03d'%int(r[1:])
    if r in INTL:return r
    m=re.fullmatch(r'(РБ|RB|РҶ|RJ|РЧ)([0-9]{1,3})',r)
    if not m:return ''
    n=int(m[2])
    if m[1] in ('РБ','RB'):return 'РБ%02d'%n if 1<=n<=19 else ''
    return 'РҶ%03d'%n if 1<=n<=95 else ''

def shield(s):
    if s:return (0,'rb') if s.startswith('РБ') else (1,'rj') if s.startswith('РҶ') else (2,'e') if s.startswith('E') else (3,'ah')

def routes(raw,network=''):
    if not isinstance(raw,(tuple,list,set)):raw=[raw]
    return sorted({r for s in raw for part in re.split('[,;/|]',str(s)) if (r:=route(part,network))},key=lambda r:(shield(r),r))

def street(s):
    s=' '.join(upper(s).replace('–','-').split())
    return s if re.search('[А-ЯЁҒӢҚӮҲҶ]',s) and all(c in CHARS[:-1] for c in s) else ''

def number(s):
    n=upper(s).replace(' ','').translate(str.maketrans('ABCEHKMOPTXY','АВСЕНКМОРТХУ'))
    return n if re.fullmatch(r'[0-9]{1,5}[А-ЯЁҒӢҚӮҲҶ]?(?:[/-][0-9]{1,4}[А-ЯЁҒӢҚӮҲҶ]?)?',n) else ''
