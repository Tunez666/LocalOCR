"""Local OCR profiles. Only model sessions are cached."""
from functools import lru_cache
from pathlib import Path
import re
import numpy as np
import onnxruntime as ort
from PIL import ImageOps, Image

SMART, CODE, NUMERIC = MODES = ('Smart OCR','Code OCR','Numeric OCR')

@lru_cache(maxsize=2)
def session(name):
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 3
    opts.add_session_config_entry('session.intra_op.allow_spinning','0')
    model = ort.InferenceSession(str(Path(__file__).with_name(name+'.onnx')),opts,
                                 providers=['CPUExecutionProvider'])
    chars = [''] + model.get_modelmeta().custom_metadata_map['character'].splitlines() + [' ']
    return model, chars

def normalize(image):
    gray = ImageOps.grayscale(image)
    a = np.asarray(gray)
    if np.ptp(a)<20:
        return None
    if np.median(a)<128:
        gray = ImageOps.invert(gray)
    gray = ImageOps.autocontrast(gray)
    box = gray.point(lambda x: 255 if x<168 else 0).getbbox()
    return gray.crop(box) if box else None

def numeric(text):
    text = text.replace('−','-').replace('–','-')
    if not re.search('[0-9]',text):
        return ''
    text = text.translate(str.maketrans('OoIl','0011'))
    return text if re.fullmatch(r'[0-9+()., :/%₽€$£\-]+',text) else ''

def decode(crop,mode):
    model, chars = session('eslav' if mode==SMART else 'en')
    results = {}
    identifiers = {}
    for h in (34,42,28):
        w = round(crop.width*h/crop.height)
        if not 1 <= w <= 6144:
            continue
        line = ImageOps.expand(crop.resize((w,h),Image.Resampling.LANCZOS),
                               (9,(48-h)//2),fill=255)
        x = np.zeros((1,3,48,max(320,(line.width+31)//32*32)),np.float32)
        x[0,:,:,:line.width] = np.asarray(line,np.float32)/127.5-1
        p = model.run(None,{model.get_inputs()[0].name:x})[0][0]
        ids = p.argmax(1)
        keep = (ids!=0) & (ids!=np.r_[-1,ids[:-1]])
        text = ''.join(chars[i] for i in ids[keep]).strip()
        if mode==CODE:
            text = text.replace(' ','')
        elif mode==NUMERIC:
            # A mixed identifier needs the original case and O/I/l glyphs.
            # Require agreement across scales before overriding a numeric result.
            token = text.strip()
            if (re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{4,}',token)
                    and re.search('[0-9]',token)
                    and re.search('[A-Za-z]',token)
                    and ('_' in token or re.search('[A-Za-z]',token.translate(str.maketrans('', '', 'OoIl'))))):
                identifiers.setdefault(token,[]).append(float(p.max(1)[keep].mean()))
                continue
            text = numeric(text)
        if text:
            results.setdefault(text,[]).append(float(p.max(1)[keep].mean()))
    if identifiers and (not results or max(map(len,identifiers.values()))>=2):
        results = identifiers
    return sorted(results,key=lambda t: np.mean(results[t])+0.045*len(results[t]),reverse=True)

def runs(mask):
    edges = np.flatnonzero(np.diff(np.r_[False,mask,False]))
    return list(zip(edges[::2],edges[1::2]))

def lines(crop):
    ink = np.asarray(crop)<168
    bands = runs(ink.any(axis=1))
    if not bands:
        return
    # Join detached dots and accents to their closest text band.
    height = np.percentile([b-a for a,b in bands],75)
    merged = []
    for a,b in bands:
        if merged and a-merged[-1][1]<=max(1,height*.24) and (
                b-a<height*.45 or merged[-1][1]-merged[-1][0]<height*.45):
            merged[-1] = (merged[-1][0],b)
        else:
            merged.append((a,b))
    typical = np.median([b-a for a,b in merged])
    gaps = [a-prev for (_,prev),(a,_) in zip(merged,merged[1:])]
    threshold = max(typical*.95,min(typical*1.35,min(gaps,default=0)+typical*.65))
    previous = None
    for a,b in merged:
        cols = np.flatnonzero(ink[a:b].any(axis=0))
        if previous is not None and a-previous>threshold:
            yield None
        yield crop.crop((cols[0],a,cols[-1]+1,b))
        previous = b

def words(line):
    # Split very long lines only at visible word boundaries.
    if line.width < line.height*42:
        yield line
        return
    spaces = runs((np.asarray(line)>=168).all(axis=0))
    start = 0
    for a,b in spaces:
        if a-start>line.height*26 and b-a>=line.height*.27:
            yield line.crop((start,0,a,line.height))
            start = b
    yield line.crop((start,0,line.width,line.height))

def check_scripts(image,text):
    tokens = text.split(' ')
    ru = lambda s: bool(re.search('[А-Яа-яЁё]',s))
    if not ru(text) or not re.search('[a-zA-Z]',text):
        return text
    spaces = runs((np.asarray(image)>=168).all(axis=0))
    if len(spaces)<len(tokens)-1:
        return text
    gaps = sorted(sorted(spaces,key=lambda ab:ab[0]-ab[1])[:len(tokens)-1])
    similar = str.maketrans('АВЕКМНОРСТХаеорсухкт','ABEKMHOPCTXaeopcyxkt')
    for i,word in enumerate(tokens):
        surrounded = 0<i<len(tokens)-1 and ru(tokens[i-1]) and ru(tokens[i+1])
        if not (word.isalpha() and re.search('[a-zA-Z]',word) and (ru(word) or surrounded)):
            continue
        left = gaps[i-1][1] if i else 0
        right = gaps[i][0] if i<len(gaps) else image.width
        piece = normalize(image.crop((left,0,right,image.height)))
        if piece is None:
            continue
        choices = decode(piece,SMART)
        if choices and re.fullmatch('[а-яА-ЯёЁ]+',choices[0]) and (
                choices[0].translate(similar)==word.translate(similar)):
            tokens[i] = choices[0]
    return ' '.join(tokens)

def recognize(image,mode=CODE):
    if mode not in MODES:
        raise ValueError(mode)
    crop = normalize(image)
    if crop is None:
        return []
    if mode!=SMART:
        return decode(crop,mode)
    rows = []
    for line in lines(crop):
        if line is None:
            rows.append('')
            continue
        pieces = []
        for part in words(line):
            choices = decode(part,SMART)
            if not choices:
                return []
            pieces.append(check_scripts(part,choices[0]))
        rows.append(' '.join(pieces))
    return ['\n'.join(rows)] if rows else []

def read(image,digits=False):
    return recognize(image,NUMERIC if digits else CODE)

