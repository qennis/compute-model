import re
t=open('work/sources/A2-002.txt',encoding='utf-8').read()
# parse "name qty qty 未变化" and DHF row
rows=re.findall(r'([^\d\s][^\d]*?)\s+(\d+)\s+(\d+)\s+未变化',t)
rows2=[]
for n,a,b in rows:
    n=re.sub(r'.*(?:设备具体变化情况见下表。|表 2\.3-5 主要生产装置变化情况设备名称 数量（台/套） 变化量（台/套）原环评 现变更情况|\[PDF p\.1\d\] )','',n).strip()
    rows2.append((n,int(a),int(b)))
tot=sum(b for n,a,b in rows2)
print(len(rows2),'rows; total units (现) excl DHF =',tot,'; EIA =',sum(a for n,a,b in rows2))
cats={'inspect/metrology':['检查','量测','测量','检验','测厚','检测','显微镜','推球','滴定','CVS','电阻'],
 'litho/coat':['涂胶','显影','光刻','去胶'],'clean':['清洗'],'bond':['键合'],}
for n,a,b in rows2: print(b,n)
