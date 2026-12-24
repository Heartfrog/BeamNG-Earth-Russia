"""Kazakhstan designations in current OSM tags, including mixed-script KАZ."""
import re,unicodedata
INTL=set('E003 E011 E012 E013 E014 E015 E016 E018 E019 E38 E40 E121 E123 E125 E127 AH5 AH6 AH7 AH60 AH61 AH62 AH63 AH64 AH67 AH68 AH70'.split())
LEGACY=set('M36 M39 A2 A3 A6 A19 A305 A321 A350 P17 P133 P254'.split())
def upper(s):return unicodedata.normalize('NFC',str(s or '')).upper().strip()
def route(text,network=''):
    net=upper(network)
    if re.match('[A-Z]{2}:',net) and not net.startswith('KZ:'):return ''
    ref=re.sub(r'\s','',upper(text)).replace('–','-').replace('—','-').translate(str.maketrans('КАМЕРН','KAMEPH'))
    if ref.isdigit():
        ref={'E-ROAD':'E','E_ROAD':'E','ASIANHIGHWAY':'AH','AH':'AH','KZ:KAZ':'KAZ'}.get(net,'')+ref
    m=re.fullmatch(r'KZ-?(\d\d)-?(\d\d)',ref)
    if m and '00' not in m.groups():return 'KZ'+'-'.join(m.groups())
    ref=ref.replace('-','')
    if re.fullmatch(r'KAZ\d{1,2}',ref) and 1<=int(ref[3:])<=23:return 'KAZ%02d'%int(ref[3:])
    if ref in INTL:return ref
    if ref in LEGACY:return ref[0]+'-'+ref[1:]
    return ''

def shield(r):
    if r:return (2,'e') if r.startswith('E') else (3,'ah') if r.startswith('AH') else (1,'kz') if r.startswith('KZ') else (0,'kaz')

def routes(raw,network=''):
    if not isinstance(raw,(list,tuple,set)):raw=[raw]
    return sorted({r for s in raw for t in re.split('[,;/|]',str(s)) if (r:=route(t,network))},key=lambda r:(shield(r),r))
