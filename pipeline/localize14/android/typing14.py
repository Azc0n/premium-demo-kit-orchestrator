"""Satisfy the app's three visible response lines using semantic newline breaks."""
import itertools,unicodedata

def shape(text,responses=None,pairs=()):
    if text.count('\n')>=2:return text
    def width(s):
        return sum(.57 if c.isspace() or c in 'ilj,.;!t' else 1.95 if unicodedata.east_asian_width(c) in 'WF' else 1.14 if c.isupper() else 1. for c in s)
    if width(text)>83:return text
    sync=responses is not None
    fixed=responses['text'] if sync else None
    import difflib
    points={}
    if sync:
        for a,b,count in difflib.SequenceMatcher(None,text,fixed,autojunk=False).get_matching_blocks():
            for i in range(a,a+count):
                if text[i]==' ':points[i]=i+b-a
    else:points={i:i for i,c in enumerate(text) if c==' '}
    for wrong,right in pairs:
        n=text.find(wrong)
        if n>=0:
            for i in range(n,n+len(wrong)):points.pop(i,None)
    if len(points)<2:raise ValueError('AI line breaks '+text)
    def score(pair):
        a,b=pair
        rows=[text[:a],text[a+1:b],text[b+1:]]
        widths=list(map(width,rows))
        return max(widths)-min(widths)+sum(max(0.,v-29)**2 for v in widths)-sum(2.2 for r in rows[:2] if r and r[-1] in '.!,?؟')
    a,b=min(itertools.combinations(points,2),key=score)
    def split(s,i,j):return s[:i]+'\n'+s[i+1:j]+'\n'+s[j+1:]
    if sync:responses['text']=split(fixed,points[a],points[b])
    return split(text,a,b)
