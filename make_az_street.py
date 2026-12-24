"""Original Azerbaijani ads and tiled shelter panels."""
import math
from make_am_street import build
ADS=[
 ('NAR','TƏBİİ NAR ŞİRƏSİ','821e3c','ff8155','fruit'),
 ('XƏZƏR','SAHİLDƏ İSTİRAHƏT','08496f','54c8c9','lake'),
 ('ÇAY','LƏNKƏRAN ÇAYI','124634','deb451','cup'),
 ('ŞƏKİ','TARİXLƏ TANIŞ OL','38283a','ee9646','mount'),
 ('ALMA','QUBA BAĞLARINDAN','3a4e19','ff9964','fruit'),
 ('TƏNDİR','İSTİ ÇÖRƏK','7b3221','f9b755','bread'),
 ('RABİTƏ','SÜRƏTLİ İNTERNET','402175','bd9af2','bars'),
 ('BAKI','CAZ FESTİVALI','102044','ea6431','bars'),
 ('BULAQ','TƏBİİ MİNERAL SU','1068a2','88e5e5','mount'),
 ('MEYVƏ','YERLİ MƏHSUL','66203a','eea81f','fruit'),
 ('ŞAHDAĞ','DAĞLARA SƏYAHƏT','084551','69adb2','mount'),
 ('LAVAŞ','HƏR GÜN TƏZƏ','723624','f3c463','bread')]
LABELS=['XƏZƏR','ALOV','YAŞIL','DAYANACAQ','MARKET','ƏRZAQ','TƏNDİR','ÇÖRƏK',
        'MEYVƏ','ALMA','QARPIZ','NAR','ÇAYXANA','KABAB','AÇIQDIR','SƏRİN SU']
PALETTE='1461af c92b36 00825d 13558e 8c2b36 00585a 964121 774432 277344 8a2431 165b4d 9f1837 114838 972d1b 156078 1667a4'.split()
def mosaic(d,i):
    cols=['102f52 12899c 79c9c5 f7d89b cb4834','4e2032 943347 d67341 ffe0af 1c7272',
          '183c53 236584 ebb74b fcf0cd ad3930','273753 197265 8ec57b efd59c e17236'][i].split()
    for x in range(0,512,8):
        for y in range(0,256,8):
            j=1+int(math.sin(x/41+y/43)>.2)
            if i==0:
                if (x-355)**2+(y-79)**2<51**2:j=4
                if y>141+13*math.sin(x/45+y/28):j=int(y/16+math.sin(x/33))%3
                if 89<x<234 and y<147 and y>31+abs(x-210)*.94:j=3
                if 72<x<263 and 147<y<174-abs(x-163)*.13:j=4
            elif i==1:
                if y>160+19*math.sin(x/27):j=0
                for a in (111,253,397):
                    if (x-a)**2+(y-137)**2<61**2:j=3 if (x-a)**2+(y-137)**2>49**2 else (x//8+y//8)%2
                    if abs(x-a)<24 and 46+17*math.cos(x/7)<y<90:j=4
            elif i==2:
                for m in (105,245,385):
                    r=math.hypot(x-m,y-128);angle=math.atan2(y-128,x-m)
                    if r<70+21*math.cos(8*angle):j=3 if r>48 else 4 if r>21 else 2
            else:
                if (x-350)**2+(y-65)**2<44**2:j=4
                if y>48+abs(x-149)*.72 or y>117+abs(x-346)*.65:j=3 if y<96 else 0
                if y>188+14*math.sin(x/36):j=1
            if y<20 or y>233:j=3 if (x//16)%2 else 0
            d.rectangle((x,y,x+6,y+6),'#'+cols[j])
if __name__=='__main__':build('bne_az_street',ADS,LABELS,PALETTE,mosaic)
