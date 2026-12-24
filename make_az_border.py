"""Rebuild Azerbaijani two-sided border boards using the shared Persian-aware renderer."""
from make_am_border import build

NAME='bne_az_border'
BOARDS={
 'RU':('RUSİYA','АЗЕРБАЙДЖАН   •   РОССИЯ','ПОГРАНИЧНЫЙ КОНТРОЛЬ'),
 'GE':('GÜRCÜSTAN','აზერბაიჯანი   •   საქართველო','სასაზღვრო კონტროლი'),
 'AM':('ERMƏNİSTAN','ԱԴՐԲԵՋԱՆ   •   ՀԱՅԱՍՏԱՆ','ՍԱՀՄԱՆԸ ՓԱԿ Է'),
 'IR':('İRAN','آذربایجان   •   ایران','کنترل مرزی'),
 'TR':('TÜRKİYƏ','AZERBAYCAN   •   TÜRKİYE','SINIR KONTROLÜ')}

if __name__=='__main__':
    build(NAME,BOARDS,'AZƏRBAYCAN','SƏRHƏD NƏZARƏTİ','SƏRHƏD BAĞLIDIR',('AM',))
