from pathlib import Path
from PIL import Image,ImageDraw
pages='service clock home orders location decision audit factor lab records manual'.split()
for mobile in [False,True]:
 size=(180,370) if mobile else (330,240)
 cols=6 if mobile else 4
 sheet=Image.new('RGB',(cols*size[0],(len(pages)+cols-1)//cols*(size[1]+18)),'#ccd4d4')
 pen=ImageDraw.Draw(sheet)
 for i,key in enumerate(pages):
    path=Path('private/qa')/(key+('-mobile' if mobile else '')+'.png')
    if not path.exists():continue
    im=Image.open(path)
    left=i%cols*size[0];top=i//cols*(size[1]+18)
    pen.text((left,top),key+' '+str(im.size),fill='black')
    im=im.crop((0,0,im.width,min(im.height,int(size[1]*im.width/size[0]))))
    im.thumbnail(size)
    sheet.paste(im,(left,top+18))
 sheet.save('private/qa/'+('narrow' if mobile else 'wide')+'.png')
