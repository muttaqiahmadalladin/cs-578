"""Rebuild both figures from the paired analysis. Requires reportlab."""
import json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor as col

here = Path(__file__).resolve().parent
data = list(json.loads((here.parent/'results/tied_budget.json').read_text()).values())
blue, orange, ink, grid = '#12648a', '#b4451e', '#202a33', '#cfd7dc'

def page(name, height):
    c = Canvas(str(here / ('fig-' + name + '.pdf')), pagesize=(246, height), invariant=1)
    c.setTitle(name)
    c.setAuthor('')
    c.setLineCap(1)
    return c

def label(x,y,text,sz=8,tint=ink,bold=False,pos=0):
    c.setFillColor(col(tint))
    c.setFont('Helvetica-Bold' if bold else 'Helvetica',sz)
    [c.drawString,c.drawCentredString,c.drawRightString][pos](x,y,str(text))

def line(x,y,X,Y,tint=grid,w=.45,dashed=False):
    c.setStrokeColor(col(tint))
    c.setLineWidth(w)
    c.setDash([2,2] if dashed else [])
    c.line(x,y,X,Y)
    c.setDash([])

def dot(x,y,tint,solid=True,dia=False):
    c.setStrokeColor(col(tint))
    c.setFillColor(col(tint if solid else '#ffffff'))
    c.setLineWidth(.8)
    if dia:
        p=c.beginPath()
        p.moveTo(x-2.4,y)
        for pt in [(x,y+2.4),(x+2.4,y),(x,y-2.4)]: p.lineTo(*pt)
        p.close()
        c.drawPath(p,fill=1)
    else:
        c.circle(x,y,1.65,fill=1)

c=page('budget',164)
label(2,154,'Accuracy (%)',8,bold=True)
for x,name,color in [(78,'Luna',blue),(107,'Terra',orange)]:
    label(x,154,name,8,color,True)
for x,k in [(140,'1 call'),(189,'5 calls')]:
    line(x,157,x+14,157,ink,1.1,k=='1 call')
    dot(x+7,157,ink,k!='1 call')
    label(x+18,154,k,7.8)
Y=lambda p: 30+(p-28)*3.05
for l,xs,title in [(22,[1,2,4,8,16,32,64],'Draws per problem'),(151,[1,2,3,4,5],'Calls per value')]:
    X=lambda i: l+i*91/(len(xs)-1)
    label(l+45.5,2,title,8,bold=True,pos=1)
    for p in [30,40,50,60]:
        line(l-1,Y(p),l+92,Y(p))
        label(l-5,Y(p)-2.5,p,7.5,pos=2)
    for i,n in enumerate(xs): label(X(i),17,n,7.5,pos=1)
    for model,color in zip(data,[blue,orange]):
        for k in ([5,1] if l==22 else [5]):
            ys=[Y(100*model['overall'][f'curve{k}_{n}' if l==22 else f'draw{n}'][0]) for n in xs]
            for i in range(len(ys)-1):
                line(X(i),ys[i],X(i+1),ys[i+1],color,1.25,k==1)
            for i,y in enumerate(ys): dot(X(i),y,color,k==5)
c.save()

c=page('rank',155)
label(1,145,'Correct value',8,bold=True)
label(77,145,'Change in count contribution (points)',8,bold=True)
X=lambda p: 76+(p+16)*6.15
for p in [-16,-12,-8,-4,0,4,8]:
    x=X(p)
    line(x,33,x,137,grid if p else ink,.45 if p else .8)
    label(x,23,p,7.5,pos=1)
for i,(g,name) in enumerate([('most','Most frequent'),('middle','Intermediate'),('least','Least frequent')]):
    y=121-36*i
    label(1,y+1,name,8,bold=True)
    label(1,y-9,'n = '+str(data[0][g]['n']),7.7)
    for j,(model,color) in enumerate(zip(data,[blue,orange])):
        yy=y+5-j*13
        m,lo,hi=[X(z*100) for z in model[g]['weight_change']]
        line(lo,yy,hi,yy,color,1.3)
        for x in [lo,hi]: line(x,yy-2,x,yy+2,color,.8)
        dot(m,yy,color)
        dot(X(model[g]['null_change'][0]*100),yy+3.7,color,False,True)
for x,s,tint in [(6,'Luna',blue),(50,'Terra',orange),(105,'Permuted scores',ink)]:
    dot(x,7,tint,x!=105,x==105)
    label(x+6,4.4,s,8,tint,True)
c.save()
