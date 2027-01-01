# Builds tafsir59.js (Al-Hashr) from its englishtafsir.com page: introduction, the translation cut at each verse, and the
# footnotes under their verses. The source runs the end of verse 23 into verse 24; "(He is Allah)" opens verse 24.
# Usage (from the repository root): python3 -I tools/build_tafsir59.py PAGE_HTML
import re,html,json,sys
h=open(sys.argv[1],'rb').read().decode('cp1252','replace')
def paras(s):
    s=re.sub(r'\s+',' ',s); s=re.sub(r'(?i)<(br|/p|p|/li|li|/blockquote|blockquote|/ol|ol|/ul|ul|/h\d)\b[^>]*>','\n',s)
    return [q for q in (re.sub(r'\s+',' ',x).strip() for x in html.unescape(re.sub(r'<[^>]+>','',s)).split('\n')) if q]
notes={int(m[1]):paras(m[2]) for m in re.finditer(r'(?is)<div id="?sdfootnote(\d+)"?[^>]*>(.*?)</div>',h)}
for n,p in notes.items(): p[0]=re.sub(r'^%d\s*'%n,'',p[0])
intro=[]
end=h.lower().find('sdfootnote1anc'); head=h[:end]
parts=re.split(r'(?is)<h2\b[^>]*>(.*?)</h2>',head)
for i in range(1,len(parts),2):
    body=parts[i+1]
    if i+2>=len(parts): body=body[:re.search(r'(?is)<p\b(?:(?!<p\b).)*?In\s+the\s+name\s+of\s+Allah',body).start()]
    intro.append([' '.join(paras(parts[i])),paras(body)])
# the translation, cut where each verse begins
tr=re.sub(r'(?is)<sup>\s*(\d+)\s*</sup>',r' ⟦\1⟧ ',h[h.rfind('<',0,h.lower().find('all that there is in the heavens')):h.lower().find('<div id="sdfootnote1"')])
tr=' '.join(paras(tr)); tr=tr[tr.index('All that there is'):]
tr=re.sub(r'\[\d+(?:-\d+)?\]\s*','',tr)
tr=re.sub(r'⟦(\d+)⟧',r'[\1]',tr)
for a,b in [(':hem','them'),('eve before','even before'),('ale truly','are truly'),('forgive us ,','forgive us,'),('Allah . is','Allah is'),('transgressors The','transgressors. The'),('help you. "','help you."')]:
    assert a in tr,a; tr=tr.replace(a,b)
START=['All that there is','He it is Who drove','Had Allah not decreed','All this happened','Whatever palm trees','And the properties','Whatever Allah restored','(Moreover, the properties)','(And it is also for those) who believed','(And it is also for those) who come','Have [22]','If they are driven out, these','In their hearts','They will never fight','They are even like','They are like Satan','The end of both','O you [28]','Do not be like','The dwellers of Hell','Had We sent','He [32]','He is Allah, besides Whom','Who is the Planner']
at=[]; p=0
for s in START:
    p=tr.index(s,p); at.append(p); p+=len(s)
V={}
for i,a in enumerate(at):
    c=tr[a:at[i+1] if i+1<len(at) else len(tr)]; ns=[int(x) for x in re.findall(r'\[(\d+)\]',c)]
    t=re.sub(r'\s+',' ',re.sub(r'\[\d+\]',' ',c)).strip(); t=re.sub(r' ([,.!?;:])',r'\1',t)
    if i==23: t='(He is Allah) '+t.replace('Him. and','Him, and')
    V[i+1]={'t':t,'n':[[n,'\n'.join(notes[n])] for n in ns]}
got=sorted(n for v in V.values() for n,_ in v["n"])
assert got==list(range(1,49))
d={'url':'http://www.englishtafsir.com/Quran/59/index.html','src':"The Meaning of the Qur'an, from englishtafsir.com",'intro':intro,'v':V,'files':[],'seg':{}}
open('tafsir59.js','w').write("// Surah Al-Hashr: Tafhim al-Qur'an (\"The Meaning of the Qur'an\") as transcribed on englishtafsir.com, which lets anyone\n// copy it into a website with a link back.\nwindow.TAFSIR = Object.assign(window.TAFSIR || {}, { 59: "+json.dumps(d,ensure_ascii=False,separators=(',',':'))+' });\n')
