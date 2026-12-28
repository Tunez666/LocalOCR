"""Drawing helpers for the LocalOCR window."""
import tkinter as tk
from PIL import Image, ImageTk, ImageDraw, ImageFont
from functools import lru_cache

BG='#FAFAF8'
INK='#182F2B'
MUTED='#556963'
GREEN='#185C4E'
LINE='#DCE3DF'
MINT='#E8F1EC'
WHITE='#FFFFFF'

@lru_cache(None)
def font(name,size):
    return ImageFont.truetype(name+'.ttf',size)

class Skin:
    def __init__(self,root):
        self.scale = root.winfo_fpixels('1i')/96
    def px(self,v):
        return round(v*self.scale)
    def tile(self,w,h,fill,radius=0,border=None):
        self.factor = self.scale*3
        self.im=Image.new('RGBA',(self.px(w)*3,self.px(h)*3))
        if fill is None:
            self.d=ImageDraw.Draw(self.im)
            return
        self.d=ImageDraw.Draw(self.im)
        self.d.rounded_rectangle((0,0,self.im.width-1,self.im.height-1),
            self.u(radius),fill,outline=border,width=self.u(1))
    def u(self,n):
        return round(self.factor*n)
    def box(self,*coords):
        return tuple(self.u(k) for k in coords)
    def finish(self):
        return self.im.resize((self.im.width//3,self.im.height//3),Image.Resampling.LANCZOS)
    def text(self,x,y,s,color,size=14,face='seguisb',anchor='lm'):
        self.d.text(self.box(x,y),s,fill=color,font=font(face,self.u(size)),anchor=anchor)
    def icon(self,name,x,y,color):
        def stroke(*coords):
            self.d.line(self.box(*(n+(x if i%2==0 else y) for i,n in enumerate(coords))),
                        fill=color,width=self.u(1.65),joint='curve')
        if name=='scan':
            for i,j in [(1,1),(-1,1),(1,-1),(-1,-1)]:
                stroke(3*i,8*j,8*i,8*j,8*i,3*j)
            stroke(-5,0,5,0)
        elif name=='copy':
            self.d.rounded_rectangle(self.box(x-8,y-8,x+3,y+3),self.u(2),outline=color,width=self.u(1.6))
            self.d.rounded_rectangle(self.box(x-4,y-4,x+7,y+8),self.u(2),BG,outline=color,width=self.u(1.6))
        elif name=='tune':
            for k,p in [(-4,3),(4,-3)]:
                stroke(-9,k,p-2,k)
                stroke(p+2,k,9,k)
                self.d.ellipse(self.box(x+p-2.4,y+k-2.4,x+p+2.4,y+k+2.4),outline=color,width=self.u(1.6))
        elif name=='back':
            stroke(8,0,-7,0)
            stroke(-1,-6,-7,0,-1,6)
        elif name=='code':
            stroke(-5,-5,-10,0,-5,5)
            stroke(5,-5,10,0,5,5)
            stroke(2,-8,-2,8)
        elif name=='text':
            stroke(-7,-4,-7,-7,7,-7,7,-4)
            stroke(0,-7,0,7)
            stroke(-4,7,4,7)
        elif name=='number':
            for i in (-3,3):
                stroke(i+1.5,-8,i-1.5,8)
                stroke(-8,i,8,i)
        elif name=='tray':
            stroke(0,-8,0,3)
            stroke(-5,-2,0,3,5,-2)
            stroke(-8,2,-8,7,8,7,8,2)
        elif name=='check':
            stroke(-7,0,-2,5,7,-5)
    def control(self,label,icon,width,kind,active=False,hover=False,focus=False):
        h={'tab':43,'primary':42,'toggle':28}.get(kind,34)
        color=GREEN if active or hover else MUTED
        fill='#EBF1ED' if hover else BG
        if kind=='primary':
            color=WHITE
            fill='#10493E' if hover else GREEN
        if kind=='toggle':
            self.tile(width,h,BG)
            self.d.rounded_rectangle(self.box(1,3,width-1,25),self.u(11),GREEN if active else '#B1BFBA')
            x=width-12 if active else 12
            self.d.ellipse(self.box(x-8,6,x+8,22),WHITE)
        elif kind=='tab':
            self.tile(width,h,fill,7)
            pos=width/2-{'text':47,'code':44,'number':54}[icon]
            self.icon(icon,pos,20,color)
            self.text(pos+19,20,label,color,14,'seguisb')
            if active:
                self.d.rounded_rectangle(self.box(5,h-3,width-5,h),self.u(1.5),GREEN)
        elif kind=='primary':
            self.tile(width,h,fill,10)
            self.icon('scan',23,21,color)
            self.text(42,20,label,color,14)
            self.d.rounded_rectangle(self.box(width-102,9,width-10,33),self.u(5),'#347366')
            self.text(width-56,20,'Ctrl + Alt + R',WHITE,12,'seguisb','mm')
        else:
            self.tile(width,h,fill,7)
            if kind=='muted':
                color='#899D96'
            self.icon(icon,17,17,color)
            self.text(34,16,label,color,13)
        if focus:
            self.d.rounded_rectangle(self.box(1,1,width-1,h-1),self.u(7),outline='#83A89B',width=self.u(1.4))
        base=Image.new('RGBA',self.im.size,MINT if kind=='primary' else BG)
        base.alpha_composite(self.im)
        self.im=base
        return self.finish()
    def illustration(self,mode):
        self.tile(184,106,None)
        for angle,fill,x,y in [(12,'#B5D1C3',-6,0),(-9,'#D1E4DA',6,1),(0,WHITE,0,2)]:
            sheet=Image.new('RGBA',self.im.size)
            d=ImageDraw.Draw(sheet)
            d.rounded_rectangle(self.box(46+x,20+y,138+x,86+y),self.u(10),fill,outline='#A2C0B2',width=self.u(.8))
            self.im.alpha_composite(sheet.rotate(angle,resample=Image.Resampling.BICUBIC))
        self.text(92,50,{'Smart OCR':'Aa','Numeric OCR':'123','Code OCR':'</>'}[mode],
                  GREEN,31,'seguisb','mm')
        for i,j in [(1,1),(-1,1),(1,-1),(-1,-1)]:
            self.d.line(self.box(92+43*i,55+27*j,92+52*i,55+27*j,92+52*i,55+18*j),
                        fill=GREEN,width=self.u(2.3))
        self.d.rounded_rectangle(self.box(27,63,157,65),self.u(1),'#DE8055')
        self.d.ellipse(self.box(152,60,160,68),'#DE8055')
        return self.finish()

class Action(tk.Button):
    def __init__(self,parent,skin,label,icon,width,command,kind='plain',background=BG):
        self.skin,self.title,self.symbol,self.size,self.kind=skin,label,icon,width,kind
        self.active=self.hover=self.focused=False
        super().__init__(parent,text=label,command=command,bd=0,highlightthickness=0,
                         relief='flat',overrelief='flat',bg=background,activebackground=background,
                         padx=0,pady=0,cursor='hand2',takefocus=1)
        for event,key,value in [('Enter','hover',True),('Leave','hover',False),
                                 ('FocusIn','focused',True),('FocusOut','focused',False)]:
            self.bind('<'+event+'>',lambda e,k=key,v=value:self.update_state(k,v))
        self.bind('<Return>',lambda e:self.invoke())
        self.paint()
    def update_state(self,key,value):
        setattr(self,key,value)
        self.paint()
    def paint(self):
        self.img=ImageTk.PhotoImage(self.skin.control(self.title,self.symbol,self.size,self.kind,
                                                     self.active,self.hover,self.focused))
        self.configure(image=self.img, cursor='arrow' if self.kind=='muted' else 'hand2')

