"""Preview exported sign faces and address UVs using the same generators as the game."""
from check_md_signs import *
from PIL import ImageDraw,ImageFont
def show(td):
    sheet=Image.new('RGB',(1500,1380),'#efefe9')
    draw=ImageDraw.Draw(sheet)
    def title(x,y,text,size,color='#123d55'):
        draw.text((x,y),text,fill=color,font=ImageFont.truetype('segoeuib.ttf',size))
    draw.rectangle((0,0,1500,100),'#123d55')
    title(34,17,'MOLDOVA    /    Indicatoare rutiere',44,'white')
    title(1275,29,'SCENERY   119',24,'#eabf75')
    def paste(face,x,y,w,h):
        with Image.open(Path(td)/(face[0]+'.dds')) as pic:
            sheet.paste(pic.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,y))
    def board(ref,label,x,y):
        row=max((r for r in md.data()['guides'] if r[4]==ref and r[6]==label),key=lambda r:len(r[5]))
        prof=md.profile(p,*row[:2])
        paste(guides.panel(0,[label],[ref]+row[5][:2],str(row[-1])+' km','road',td,'/test',prof),x,y,650,160)
    ring=uajunction.face([(-1,'R21','CĂLĂRAȘI'),(0,'M2','SOROCA'),(1,'R20','REZINA')],td,'/test',p)
    paste(ring,36,131,700,700)
    for i,(ref,label) in enumerate([('M5','EDINEȚ'),('R13','BĂLȚI'),('M1','DURLEȘTI'),('M4','TIRASPOL')]):
        board(ref,label,802,131+180*i)
    paste(md.wine_face(td,'/test','MILEȘTII MICI'),36,861,340,170)
    paste(md.kzguides.face(td,'/test','MUZEUL STICLEI',cc='md',label=md.pair),396,861,340,170)
    paste(guides.panel(1,[p.airport],[],'500 m','road',td,'/test',p),761,861,448,112)
    for j,k in enumerate(('fuel','food')):
        paste(guides.icon(k,'100 m',td,'/test'),1233+120*j,861,106,159)
    title(765,989,'AEROPORT ȘI SERVICII',21)
    atlas=Image.open('textures/bne_md_traffic.color.png')
    for j,i in enumerate((0,1,2,5,6,7,8,9,10,11,12,15)):
        a=i%4*512;b=i//4*512
        sheet.paste(atlas.crop((a,b,a+512,b+512)).resize((105,105),Image.Resampling.LANCZOS),(37+120*j,1056))
    for j,(label,num) in enumerate([('STR. 31 AUGUST 1989','78'),('STR. ALEKSANDR PUȘKIN','26'),('УЛ. 25 ОКТЯБРЯ','46')]):
        lang='east_' if j==2 else ''
        atlas=Image.open('textures/bne_md_'+lang+'addresses.color.png')
        xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),label,num,j,mdchars=md.RU if lang else md.RO)
        for quad,tex in zip(xyz.reshape(-1,4,3),uv.reshape(-1,4,2)):
            pix=np.round((quad[:,[0,2]]*[1,-1]+[1.28,.28])*175).astype(int)
            uvbox=np.round((tex*[1,-1]+[0,1])*2048).astype(int)
            a,b=pix.min(0);w,h=np.ptp(pix,axis=0)
            if w*h:
                patch_image=atlas.crop((*uvbox.min(0),*uvbox.max(0))).resize((w,h),Image.Resampling.LANCZOS)
                sheet.paste(patch_image,(int(36+j*490+a),int(1195+b)))
    title(36,1322,'Sign texture previews    /    Example junction layout and service approaches',21)
    sheet.save('docs/md-signs.jpg',quality=96,subsampling=0)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:show(td)
