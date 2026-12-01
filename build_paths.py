"""Run from the repository root: python build_paths.py"""
import csv
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

def records(name):
    for folder in [Path('docs/data'), Path('data')]:
        p = folder/name
        if p.exists():
            with p.open(encoding='utf-8-sig', newline='') as f:
                return list(csv.DictReader(f))
    raise FileNotFoundError(name)

# Match explicit action phrases in task names to a behavioral indicator.
rules = {
    'T01': ('의견 조율','부서 조율','협업','협의','협상','공동 목표'),
    'T02': ('돌발 이슈 대응','신속 파악','신속·정확 대응','리스크 발굴 및 대응','이상 트렌드 대응','생산 차질','현장 대응','변수 제거'),
    'T04': ('개선','신공법 개발','공법 혁신','대안 설계','고도화'),
    'T05': ('점검','검사','검수','검토','정합화','품질시험','품질 검증','설계 품질 관리','설계 완성도 관리','규제 부합'),
    'T06': ('책임 운영','후속 조치','성과 책임'),
    'T08': ('재시도','실패 후','재도전')
}
def build():
    try:
        raw_evaluation = records('persona-trait-evaluation.csv')
    except FileNotFoundError:
        # The deployed dashboard keeps only the qualified candidate subset.
        raw_evaluation = records('persona-trait-link-candidates.csv')
    evaluation = []
    for r in raw_evaluation:
        cluster = r.get('source') or r.get('cluster')
        trait = r.get('target') or r.get('trait_id')
        if r.get('status') != '연결 후보' or not r.get('score'):
            continue
        score = float(r['score'])
        if score > 0:
            evaluation.append({'cluster': cluster, 'trait': trait, 'score': score, 'basis': r['basis']})
    traits = {r['trait_id']:r['trait_name'] for r in records('trait_ontology.csv')}
    paths = []
    total = Counter()
    seen=set()
    for name in ['task_keywords.csv','youtube_task_keywords.csv','instagram_task_keywords.csv']:
        for r in records(name):
            key=(r['company'],r['job'],r['task_id'])
            if key in seen: continue
            seen.add(key)
            total[r['company']]+=1
            url=urlsplit(r['source_url'])
            if url.scheme not in ('http','https') or not url.netloc: continue
            for tid,terms in rules.items():
                hits=[t for t in terms if t in r['task_name']]
                if not hits: continue
                for m in evaluation:
                    if m['trait']!=tid: continue
                    paths.append(dict(cluster=m['cluster'],trait=tid,traitName=traits[tid],score=float(m['score']),basis=m['basis'],company=r['company'],job=r['job'],task=r['task_name'],id=r['task_id'],hits=hits,quote=r['source_statement'],url=r['source_url'],source=r['source_title'],level=r['evidence_level']))
    return paths,total

if __name__=='__main__':
    paths,total=build()
    report=json.loads(Path('docs/data/personality_cluster_report.json').read_text(encoding='utf-8-sig'))
    payload={'paths':paths,'total':total,'clusters':{c['id']:c['name'] for c in report['clusters']}}
    target=Path('docs/company-paths.html')
    template=Path(__file__).with_name('paths-template.html').read_text(encoding='utf-8')
    target.write_text(template.replace('/*DATA*/',json.dumps(payload,ensure_ascii=False).replace('<','\\u003c')),encoding='utf-8')
    # Insert within the existing graph panel and jobs tab, keep the deployed user edits.
    import re
    for filename,ids in [('index.html',['personaOntologySvg','taskCompanyFilter']),('graph.html',['graph','personaOntologySvg'])]:
        p=Path('docs')/filename
        if not p.exists():continue
        s=p.read_text(encoding='utf-8')
        if 'href="company-paths.html"' in s or "href='company-paths.html'" in s:
            continue
        for anchor in ids:
            marker='companyPaths-'+anchor
            if marker in s:continue
            match=re.search(r'<(?:svg|select)\b[^>]*\bid=["\']'+anchor+r'["\'][^>]*>',s,re.I)
            if not match:continue
            # Add a contextual link after the control or SVG, outside its markup.
            tag='svg' if match.group().lower().startswith('<svg') else 'select'
            pos=s.index('</'+tag+'>',match.end())+len(tag)+3
            control_ids={'taskCompanyFilter':('taskCompanyFilter',''), 'graph':('company','cluster'), 'personaOntologySvg':('ontoCompanyFilter','ontoClusterFilter')}
            company_id,cluster_id=control_ids[anchor]
            link=f' <a id="{marker}" href="company-paths.html">직무분석 기업별 페르소나 경로 보기</a>'
            script=f"""<script>document.getElementById('{marker}').addEventListener('click',function(){{const q=new URLSearchParams();for(const [name,id] of [['company','{company_id}'],['cluster','{cluster_id}']]){{const value=document.getElementById(id)?.value;if(value&&value!=='ALL')q.set(name,value)}}this.href='company-paths.html?'+q}});</script>"""
            s=s[:pos]+link+script+s[pos:]
        p.write_text(s,encoding='utf-8')
    print('입력',sum(total.values()),'태스크 / 완전 경로',len(paths))
    for company,n in total.items(): print(company,n,len({p['id'] for p in paths if p['company']==company}))
