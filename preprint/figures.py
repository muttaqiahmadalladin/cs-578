"""Rebuild the figures from the paired analysis. Requires reportlab."""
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

# Proposition 3. The two curves are computed from exact binomial probabilities.
from math import comb


def pair_success(k, p, share):
    z = [comb(2*k,j)*p**j*(1-p)**(2*k-j) for j in range(2*k+1)]
    return sum(z[k+1:])+share*z[k]


c=page('threshold',154)
label(1,145,'Probability of selecting the correct answer (%)',8.7,bold=True)
X=lambda k: 23+(k-1)*213/19
Y=lambda p: 27+100*(p-52)/26
for y in [55,60,65,70,75]:
    line(X(1),Y(y),X(20),Y(y))
    label(18,Y(y)-2.5,y,8,pos=2)
for k in [1,4,8,12,16,20]:
    label(X(k),15,k,8,pos=1)
label(128,2,'Independent ratings per value',8,bold=True,pos=1)
for share,tint in [(0.9,blue),(0.5,orange)]:
    path=[Y(pair_success(k,.55,share)*100) for k in range(1,21)]
    for i in range(19):
        line(X(i+1),path[i],X(i+2),path[i+1],tint,1.35,share==.5)
    for k in [1,4,5,10,15,20]:
        dot(X(k),path[k-1],tint,share==.9)
label(X(4),Y(75.9),'Draw rule',8,blue,True)
label(X(4),Y(55.7),'Value rule',8,orange,True)
c.save()

# The same scale and row order are used for the two verifiers.
controls = list(json.loads((here.parent/'results/verification_controls.json').read_text()).values())
c=page('transitions',191)
label(1,181,'Correct value',8.2,bold=True)
label(100,181,'Contribution to accuracy change (points)',7.4,bold=True)
X=lambda x: 93+5.55*(x+13)
for x in [-12,-8,-4,0,4,8,12]:
    xx=X(x)
    line(xx,29,xx,173,ink if x==0 else grid,.65 if x==0 else .38)
    label(xx,18,x,7.7,pos=1)
states=[('tied_below','Tied to below'),('sole_below','Sole to below'),('sole_tied','Sole to tied'),
        ('below_tied','Below to tied'),('tied_tied','Tied to tied'),('below_sole','Below to sole'),
        ('tied_sole','Tied to sole')]
for i,(key,title) in enumerate(states):
    mid=162-i*20.5
    label(1,mid-2.7,title,8.2)
    for j,(row,color) in enumerate(zip(controls,[blue,orange])):
        y=mid+3.5-7*j
        center,low,high=[X(v*100) for v in row['all']['effect_'+key]]
        line(low,y,high,y,color,1.3)
        for a in [low,high]: line(a,y-1.6,a,y+1.6,color,.8)
        dot(center,y,color,j==0)
for i,(x,name,color) in enumerate([(4,'Luna',blue),(51,'Terra',orange)]):
    dot(x,6,color,i==0)
    label(x+6,3.5,name,8,color,True)
label(240,3.5,'95% paired intervals',7.6,ink,False,2)
c.save()
# Matched integer products. All nonempty subsets of the five rounds.
shared = json.loads((here.parent/'results/cross_judges.json').read_text())['arithmetic']['shared']
judges = [('Gemini','#00775f'), ('Luna',blue), ('Jev',orange)]
c=page('judges',141)
for j,(name,color) in enumerate(judges):
    x=[46,113,169][j]
    line(x-13,136,x+1,136,color,1.1,j==2)
    dot(x-6,136,color,j!=2,j==0)
    label(x+5,133,name,8,color,True)
for field,l,lo,hi,step,title in [('tie',20,0,80,20,'Top ties (%)'),('D',149,40,90,10,'Draw accuracy (%)')]:
    X=lambda k:l+22.5*(k-1)
    Y=lambda p:25+(p-lo)*84/(hi-lo)
    label(l+45,116,title,8.2,bold=True,pos=1)
    for tick in range(lo,hi+1,step):
        line(l-1,Y(tick),l+91,Y(tick))
        label(l-5,Y(tick)-2.3,tick,7.4,pos=2)
    for k in range(1,6): label(X(k),13,k,7.5,pos=1)
    for j,(name,color) in enumerate(judges):
        coords=[(X(k),Y(shared[name][f'k{k}_{field}'][0])) for k in range(1,6)]
        for a,b in zip(coords,coords[1:]): line(*a,*b,color,1.15,j==2)
        for x,y in coords: dot(x,y,color,j!=2,j==0)
label(124,1,'Ratings per distinct value',8,ink,True,1)
c.save()

# Every verifier on one map. Numbers copied from results/kaxis/judge_map.json
# (branch kaxis-experiments): one-call AUROC, change in draw accuracy from one to
# five calls in points, and its paired 95% interval. No line is fitted.
judge_map = [
    ('MATH', 'Luna',      0.520,  -3.49,  -6.32,  -0.66),
    ('MATH', 'Terra',     0.741,   7.33,   4.63,  10.13),
    ('MATH', 'Terra low', 0.965,   4.72,   3.55,   5.94),
    ('MATH', 'Sol low',   0.980,   2.77,   1.95,   3.66),
    ('Mult', 'Gemini',    0.683,  29.29,  22.07,  36.27),
    ('Mult', 'Luna',      0.546,  -4.52, -11.30,   2.78),
    ('Mult', 'Jev',       0.691,   0.15,  -4.23,   4.69),
]
c=page('map',164)
label(1,154,'Change in accuracy, one to five calls (points)',8,bold=True)
X=lambda a: 30+(a-.5)*410
Y=lambda v: 30+(v+17)*2.1
for v in [-10,0,10,20,30]:
    line(X(.5),Y(v),X(1)+4,Y(v),ink if v==0 else grid,.8 if v==0 else .45)
    label(25,Y(v)-2.6,('+' if v>0 else '')+str(v),7.5,pos=2)
for a in [.5,.6,.7,.8,.9,1.0]:
    line(X(a),Y(-17),X(a),Y(-17)-3,ink,.5)
    label(X(a),Y(-17)-11,'%.1f'%a,7.5,pos=1)
label(X(.75),3,'Ranking with one call (AUROC, 0.5 is guessing)',8,bold=True,pos=1)
for task,name,a,mid,lo,hi in judge_map:
    tint = blue if task=='MATH' else orange
    x=X(a)
    line(x,Y(lo),x,Y(hi),tint,1.3)
    for v in [lo,hi]: line(x-2,Y(v),x+2,Y(v),tint,.8)
    dot(x,Y(mid),tint,task=='MATH',task!='MATH')
    if name=='Terra low': label(x-3,Y(hi)+4,name,8,tint,True,1)
    elif name=='Sol low': label(X(1)+4,Y(0)-10,name,8,tint,True,2)
    elif (task,name)==('MATH','Luna'): label(x+6,Y(-17)+2.5,name,8,tint,True,2)
    elif name=='Jev': label(x+5,Y(0)+3,name,8,tint,True)
    else: label(x+5,Y(mid)-2.7,name,8,tint,True)
for y,name,tint in [(Y(33),'MATH, 417 pools',blue),(Y(27.5),'Multiplication, 66 pools',orange)]:
    dot(150,y,tint,tint==blue,tint!=blue)
    label(156,y-2.7,name,8,tint,True)
c.save()
