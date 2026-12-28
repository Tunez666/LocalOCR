from engine import *
from PIL import ImageDraw,ImageFont
def render(text,size=19,dark=False,font='segoeui'):
    face=ImageFont.truetype(font+'.ttf',size)
    fg,bg=('white','black') if dark else ('black','white')
    lines=text.split('\n')
    im=Image.new('RGB',(int(max(map(face.getlength,lines)))+20,len(lines)*(size+9)+10),bg)
    for i,line in enumerate(lines):
        ImageDraw.Draw(im).text((6,3+i*(size+9)),line,font=face,fill=fg)
    return im
cases=[(SMART,'Привет, мир!\nВторая строка.\n\nHello, world!'),(SMART,'Русский текст и English words'),(SMART,'First line\nSecond line'),(CODE,'Tunez_42'),(CODE,'01B42acdef8927ab942ea61cf0e991ab0123456789abcdef1234567890abcdef'),(NUMERIC,'+7 (999) 123-45-67'),(NUMERIC,'12 345,67'),(NUMERIC,'000031247'),(NUMERIC,'-42.50')]
if __name__=='__main__':
    passed = 0
    for dark in (False,True):
        for mode,text in cases:
            out=recognize(render(text,19 if not dark else 16,dark),mode)
            passed += int(bool(out) and out[0]==text)
            print(mode,'ok' if out and out[0]==text else (text,out))
    assert not recognize(Image.new('RGB',(100,24),'white'),SMART)
    assert passed==2*len(cases),passed

