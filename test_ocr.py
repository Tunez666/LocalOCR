from localocr import read
from PIL import Image, ImageDraw, ImageFont
correct = total = 0
for font in ('segoeui','consola','arial'):
    for size in (14,22):
        for text in ('Tunez_42','89200417','X7K9-B3','aB0O1Il','user.name'):
            dark = size==14
            im=Image.new('RGB',(155,40),'black' if dark else 'white')
            ImageDraw.Draw(im).text((4,3),text,font=ImageFont.truetype(font+'.ttf',size),fill='white' if dark else 'black')
            result=read(im,text.isdigit())
            total+=1
            if result and result[0]==text:
                correct+=1
            else:
                print(font,size,text,ascii(result))
print(correct,total)

