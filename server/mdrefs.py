"""Moldovan sign spelling and reference parsing, shared with the offline packer."""
import unicodedata,re
RO=" ABCDEFGHIJKLMNOPQRSTUVWXYZĂÂÎȘȚ0123456789-./'№_"
RU=" АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ0123456789-./'№ABCD_"
def upper(s):
    return ' '.join(unicodedata.normalize('NFC',str(s or '')).upper().split()).replace('Ş','Ș').replace('Ţ','Ț').replace('–','-').replace('’',"'")

def route(raw,network=''):
    net=upper(network)
    if re.match('[A-Z]{2}:',net) and not net.startswith('MD:'):return ''
    s=re.sub(r'[ -]','',upper(raw)).translate(str.maketrans('МРЕ','MRE'))
    if s.isdigit():s={'E-ROAD':'E','E_ROAD':'E','MD:LOCAL':'L','MD:REGIONAL':'G'}.get(net,'')+s
    if s.startswith('E'):return s if s in ('E58','E581','E583','E584','E87') else ''
    return s if re.fullmatch(r'(M[1-5]|[RG][1-9]\d{0,2}|L[1-9]\d{0,3})(?:\.\d{1,2})?',s) else ''

def shield(r):
    if r:return {'M':(0,'md_m'),'R':(1,'md_r'),'G':(2,'md_g'),'L':(3,'md_l'),'E':(4,'e')}[r[0]]

def routes(raw,network=''):
    if not isinstance(raw,(tuple,list,set)):raw=[raw]
    return sorted({r for v in raw for part in re.split('[,;/|]',str(v)) if (r:=route(part,network))},key=lambda r:(shield(r),r))

def street(s,east=False):
    s=upper(s)
    if s in ('NAN','NONE','NULL'):return ''
    for old,new in (('STRADA ','STR. '),('BULEVARDUL ','BD. '),('ȘOSEAUA ','ȘOS. '),('УЛИЦА ','УЛ. '),('ПЕРЕУЛОК ','ПЕР. ')):
        if s.startswith(old):s=new+s[len(old):]
    if s.endswith(' УЛИЦА'):s='УЛ. '+s[:-6]
    alphabet=RU if east else RO
    return s if 2<=len(s)<=34 and all(c in alphabet[:-1] for c in s) and re.search('[А-ЯЁ]' if east else '[A-ZĂÂÎȘȚ]',s) else ''

def number(s,east=False):
    v=upper(s).replace(' ','')
    return v if re.fullmatch(r"\d{1,5}[A-ZА-Я]?(?:[/-]\d{1,4}[A-ZА-Я]?)?",v) and all(c in (RU if east else RO) for c in v) else ''
