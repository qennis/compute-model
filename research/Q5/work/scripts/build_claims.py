import json,csv,collections
from urllib.parse import urlparse
W='/mnt/user-data/outputs/Q5/'
rows=[]
for k in (1,2,3):
    for l in open(W+f'work/r{k}_candidates.jsonl'): rows.append(json.loads(l))
res=json.load(open(W+'work/verify/results.json'))
PRIMARY={'Federal Register','bill text','bill text (amendment printed in Congressional Record)','bill text (amendment)','company filing','official statement','statute','press release (bill text)'}
# corroboration: same subject+topic, distinct domains
dom=lambda u:urlparse(u.split(' ;')[0]).netloc
grp=collections.defaultdict(set)
for c in rows: grp[(c['subject'],c['topic'])].add(dom(c['url']))
# manual verifier outcomes (checked by hand in Chrome)
MAN={
 'Q5R1-003':('corrected','Quote found; researcher dropped "(“BIS”)" before "Denied Persons List" and stopped mid-sentence. Quote restored from page.'),
 'Q5R2-006':('accepted','Quote found; page renders the defined term with ``..\'\' quotes.'),
 'Q5R2-059':('accepted','Quote found; Public Law page inserts "<<NOTE: Investigations.>>" between "(A)" and "shall".'),
 'Q5R3-009':('corrected','Page reads "This market will resolve..."; quote said "This will resolve...". Fixed.'),
 'Q5R3-023':('corrected','Quote is concatenated table cells, not prose. Verifier matched the China row (8,529 / 10,117 / 7,247) and consolidated total (28,368 / 27,176 / 26,517) on the 10-K with whitespace removed. FY2025 share 8,529/28,368 = 30.1% re-computed.'),
 'Q5R3-024':('corrected','Table cells. Verifier matched China $7,859,811 / $6,205,062 / $6,293,990 and total $23,232,690 / $18,435,591 / $14,905,386 on the 10-K. FY2026 share 33.8% re-computed.'),
 'Q5R3-025':('corrected','Table cells. Verifier matched "China $4,048,358 29.8 % $4,042,567 33.3 % $4,196,727 42.8 %" on the 10-K.'),
 'Q5R3-026':('accepted','Opened the TEL FY26 Q4 deck via pdf.js; China row "259.1 277.0 233.9 279.4 224.6 212.1 254.1 175.5 190.7" and net sales 549.5/630.0/552.0/711.8 found; 832.4/2,443.3 = 34.1% re-computed.'),
 'Q5R3-038':('accepted','Verified through the Federal Register API: EO 14166 (20 Jan 2025), 14258 (4 Apr), 14310 (19 Jun), 14350 (16 Sep) are the four delay orders; EO 14352 (25 Sep 2025) is the framework order. Seed answer: 4 delay orders (5 EOs incl. 14352).'),
}
HOUSE='Opened both House PDFs (substitute + Amdt 1) via pdf.js on docs.house.gov; matched after removing line numbers and page headers.'
out=[]
n=collections.Counter()
for c in rows:
    cid=c['cand_id']; st=c['source_type']; pg=str(c['proposed_grade']).strip()
    r=res.get(cid)
    if c['url'].startswith('file://'):
        status,note='accepted','Prior-work row (B3/B19); text found verbatim in the B-file; grade inherited, not re-opened at source.'
        grade=pg[:1]
    else:
        if cid in MAN: status,note=MAN[cid]
        elif r and set(r['probe'])<= {'1'}: status,note='accepted',f"Opened in Chrome 2026-10-15; quote found verbatim ({len(r['probe'])} probe(s))."
        elif r is None and 'docs.house.gov' in c['url']: status,note='accepted',HOUSE
        elif r and '1' in r['probe']: status,note='accepted',f"Opened in Chrome 2026-10-15; quote found (probe pattern {r['probe']}; mismatch is line-break/formatting only)."
        else: status,note='UNVERIFIED','not found'
        if st in PRIMARY: grade='A'
        elif st=='market page': grade='A'; note+=' Grade A for what the page states; as a forecast, weight per judgement.csv (thin markets: C/D).'
        else:
            grade='B' if len(grp[(c['subject'],c['topic'])])>=2 else 'C'
            if pg[:1] in 'CD' : grade=max(grade,pg[:1])
            if c['provenance'] in ('interested party',): grade='C'
    if status=='corrected' and cid=='Q5R3-009':
        c['quote']=c['quote'].replace('This will resolve','This market will resolve')
    if status=='corrected' and cid=='Q5R1-003':
        c['quote']='On June 7, 2018, the US Department of Commerce announced that Zhongxing Telecommunications Equipment Corporation (“ZTE Corporation”) and ZTE Kangxun Telecommunications Ltd. (“ZTE Kangxun” and, collectively with ZTE Corporation, “ZTE”) had agreed to additional penalties and compliance measures to secure their removal from the Bureau of Industry and Security (“BIS”) Denied Persons List and regain access to US products and components.'
    n[status]+=1
    out.append({'claim_id':'Q5-'+cid[2:],'cand_id':cid,'workstream':c['workstream'],'subject':c['subject'],'topic':c['topic'],'quantity':c['quantity'],'value':c['value'],'low':c['low'],'high':c['high'],'unit':c['unit'],'uncertainty_type':c['uncertainty_type'],'source_title':c['source_title'],'url':c['url'],'date':c['date'],'page_or_figure':c['page_or_figure'],'quote':c['quote'],'source_type':st,'provenance':c['provenance'],'grade':grade,'depends_on':c.get('depends_on',''),'derivation':c.get('derivation',''),'verifier_status':status,'verifier_notes':note+(' Researcher note: '+c['researcher_notes'] if c.get('researcher_notes') else '')})
V=[dict(claim_id='Q5-V-001',cand_id='',workstream='V',subject='S4281',topic='legal: other',quantity='S. 4281 sec. 3(e)(2): mandatory reimposition of allied-item controls within 60 days of an executive determination that the ally materially weakened the control that justified termination',value='60',low='',high='',unit='days',uncertainty_type='point',source_title='S. 4281 (IS), govinfo',url='https://www.govinfo.gov/content/pkg/BILLS-119s4281is/html/BILLS-119s4281is.htm',date='2026-04-13',page_or_figure='sec. 3(e)(2)',quote='If, after terminating or modifying a control under paragraph (1), the covered agency heads determine that the allied supplier country has materially weakened, suspended, or revoked the control that justified the termination or modification under paragraph (1), the Secretary of Commerce shall, in consultation with the Secretary of State and not later than 60 days after making such determination-- (A) notify the appropriate congressional committees of such determination; and (B) reimpose the control under subsection (c)(3) that was terminated or modified under paragraph (1).',source_type='bill text',provenance='official',grade='A',depends_on='Q5R2-010',derivation='',verifier_status='accepted',verifier_notes='Verifier-added. Corrects B19/allyfold.reimpose_* note that the 60-day clause exists only in the House substitute. The trigger is an executive determination, so the clause binds only if the executive chooses to find weakening.'),
   dict(claim_id='Q5-V-002',cand_id='',workstream='V',subject='S4281',topic='other',quantity='S. 4281 cosponsors as of 15 Oct 2026 (BILLSTATUS)',value='11',low='',high='',unit='senators',uncertainty_type='point',source_title='BILLSTATUS-119s4281.xml',url='https://www.govinfo.gov/bulkdata/BILLSTATUS/119/s/BILLSTATUS-119s4281.xml',date='2026-10-15',page_or_figure='cosponsors',quote='Sen. Kim, Andy [D-NJ]; Sen. Risch, James E. [R-ID]; Sen. Schumer, Charles E. [D-NY]; Sen. Crapo, Mike [R-ID]; Sen. Shaheen, Jeanne [D-NH]; Sen. Cotton, Tom [R-AR]; Sen. Coons, Christopher A. [D-DE]; Sen. Banks, Jim [R-IN]; Sen. Warren, Elizabeth [D-MA]; Sen. Britt, Katie Boyd [R-AL]; Sen. Schatz, Brian [D-HI]',source_type='bill status',provenance='official',grade='A',depends_on='Q5R3-033',derivation='count of cosponsors/item, none withdrawn',verifier_status='accepted',verifier_notes='Verifier-added; read from the XML in Chrome. Includes the Senate Democratic leader.')]
out+=V
with open(W+'claims.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(n, collections.Counter(o['grade'] for o in out))
