"""Kyrgyz route numbers. Keep the domestic М-xxx series distinct from Soviet M41."""
import re,unicodedata

INTL={'E007','E010','E011','E60','E125','AH5','AH7','AH61','AH65'}

def upper(value):
    return unicodedata.normalize('NFC',str(value or '')).strip().upper()

def route(raw,network=''):
    net=upper(network)
    if re.match('[A-Z]{2}:',net) and not net.startswith('KG:'):return ''
    r=re.sub(r'[\s–—-]','',upper(raw)).translate(str.maketrans('МЕАН','MEAH'))
    if r.isdigit():
        r={'E-ROAD':'E','E_ROAD':'E','AH':'AH','ASIANHIGHWAY':'AH',
           'KG:NATIONAL':'EM','KG:REGIONAL':'M'}.get(net,'')+r
    if r in ('E7','E10','E11'):r='E'+r[1:].zfill(3)
    if r in INTL:return r
    if re.fullmatch('[ЭE]M[0-9]{1,2}',r) and 1<=int(r[2:])<=23:
        return 'ЭМ-%02d'%int(r[2:])
    if r in ('M41','A365') and net!='KG:REGIONAL':return r[0]+'-'+r[1:]
    if re.fullmatch('M[0-9]{3}',r) or (net=='KG:REGIONAL' and re.fullmatch('M[0-9]{1,2}',r)):
        if 1<=int(r[1:])<=122:return 'М-%03d'%int(r[1:])
    return ''

def shield(r):
    if r:return (2,'e') if r.startswith('E') else (3,'ah') if r.startswith('AH') else (0,'em') if r.startswith('ЭМ') else (1,'m')

def routes(raw,network=''):
    if not isinstance(raw,(tuple,list,set)):raw=[raw]
    return sorted({r for s in raw for part in re.split('[,;/|]',str(s))
                   if (r:=route(part,network))},key=lambda r:(shield(r),r))
