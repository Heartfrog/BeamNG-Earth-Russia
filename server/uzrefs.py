"""Uzbek common and international road designations, Latin-script plaque glyphs."""
import re,unicodedata
CHARS=" ABCDEFGHIJKLMNOPQRSTUVWXYZÁǴÍİŃÓÚÄÉʻʼ0123456789-./_"
INTL={'E003','E004','E005','E006','E007','E40','E60','E123','AH5','AH7','AH62','AH63','AH65'}
MAIN={'M34','M37','M39','M41','A373','A376','A377','A378','A379','A380','A381'}

def upper(s):
    text=' '.join(unicodedata.normalize('NFC',str(s or '')).upper().split())
    text=re.sub("[‘’ʻʼʽ'´`′ʹˈ]",'ʼ',text).replace('–','-').replace('—','-')
    return re.sub('([OG])ʼ',r'\1ʻ',text)

def route(raw,network=''):
    net=upper(network)
    if re.match('[A-Z]{2}:',net) and not net.startswith('UZ:'):return ''
    r=re.sub(r'[\s-]','',upper(raw)).translate(str.maketrans('МАЕНДБ','MAEHDB'))
    if r.isdigit():
        r={'E-ROAD':'E','E_ROAD':'E','AH':'AH','ASIANHIGHWAY':'AH','UZ:STATE':'D'}.get(net,'')+r
    if re.fullmatch('E0*[3-7]',r):r='E%03d'%int(r[1:])
    if r in INTL or r in MAIN:return r
    if r in ('A373A','A373B','M37A','M39A','M39B'):return r[:-1]+r[-1].lower()
    m=re.fullmatch('D([0-9]{1,3})([A-Z]?)',r)
    if m and 1<=int(m[1])<=240:return 'D%03d'%int(m[1])+m[2].lower()
    return ''

def shield(s):
    if s:return (2,'e') if s.startswith('E') else (3,'ah') if s.startswith('AH') else (1,'uz_d') if s.startswith('D') else (0,'uz_ma')

def routes(raw,network=''):
    if not isinstance(raw,(tuple,list,set)):raw=[raw]
    return sorted({r for v in raw for t in re.split('[,;/|]',str(v)) if (r:=route(t,network))},key=lambda r:(shield(r),r))

def street(s):
    n=upper(s)
    return n if n not in ('NONE','NAN','NULL') and 2<=len(n)<=34 and re.search('[A-Z]',n) and all(c in CHARS[:-1] for c in n) else ''

def number(s):
    n=upper(s).replace(' ','').translate(str.maketrans('АБВГДЕКМНОРСТХ','ABVGDEKMNOPSTX'))
    return n if re.fullmatch(r'[0-9]{1,5}[A-Z]?(?:[/-][0-9]{1,4}[A-Z]?)?',n) else ''
