from __future__ import annotations
import re
import pandas as pd
import streamlit as st
from persona_engine.hf_loader import load_hf_dataset, load_uploaded_persona_csv

st.set_page_config(page_title="Career Persona Intelligence", page_icon="🎯", layout="wide")
st.title("Career Persona Intelligence")
st.caption("Nemotron 20대 페르소나 × 대기업 직무 인터뷰 × 개인별 직무 매칭")
st.markdown("""
<style>
[data-testid="stAppViewContainer"]{background:#f5f7fb}
[data-testid="stMetric"]{background:white;padding:16px;border:1px solid #e4e9f1;border-radius:12px}
.block-container{padding-top:2rem}
</style>
""", unsafe_allow_html=True)

ROLES = {
"공정·생산기술":["공정","생산","양산","설비조건","라인","제조","공정개선","수율","작업편성"],
"설비·기계":["설비","기계","보전","정비","유지보수","기구","메커니즘","고장"],
"연구개발·설계":["연구","개발","설계","실험","검증","소재","회로","제품"],
"품질·신뢰성":["품질","검사","평가","신뢰성","불량","클레임","원인분석"],
"구매·SCM":["구매","조달","원가","협력사","공급망","물류","재고","협상"],
"데이터·AI":["데이터","분석","AI","인공지능","최적화","알고리즘","통계","자동화"],
"영업·마케팅":["영업","마케팅","고객","시장","브랜드","매출","상품기획","커뮤니케이션"],
"기획·경영지원":["전략","기획","재무","인사","조직","사업관리","프로젝트","예산"],
}
ROLE_PROFILES = {
"공정·생산기술":{"problem":2,"data":2,"field":3,"detail":2,"team":2,"execution":3},
"설비·기계":{"problem":3,"data":1,"field":3,"detail":3,"team":1,"execution":3},
"연구개발·설계":{"problem":3,"data":3,"field":1,"detail":3,"team":2,"execution":2},
"품질·신뢰성":{"problem":3,"data":3,"field":2,"detail":3,"team":2,"execution":2},
"구매·SCM":{"problem":2,"data":2,"field":2,"detail":2,"team":3,"execution":2},
"데이터·AI":{"problem":3,"data":3,"field":1,"detail":2,"team":2,"execution":2},
"영업·마케팅":{"problem":2,"data":2,"field":1,"detail":1,"team":3,"execution":3},
"기획·경영지원":{"problem":2,"data":2,"field":1,"detail":2,"team":3,"execution":2},
}
SOURCES = [
("현대자동차","공식 직무소개","https://talent.hyundai.com/team/introduction.hc","차량시스템·에너지솔루션·로보틱스·기술경영·소재개발"),
("현대자동차","공식 직무 인터뷰","https://talent.hyundai.com/team/list.hc","데이터 사이언티스트·플랫폼·마케팅·공정기술·품질"),
("현대자동차","공식 채용 YouTube","https://www.youtube.com/@recruit_hyundai","Team Hyundai 직무인터뷰·R&D·구매"),
("삼성전자","공식 직무소개","https://www.samsung.com/sec/about-us/careers/job-fields/kr/","연구개발·설계·소자개발 등"),
("삼성 커리어스","영상 직무 콘텐츠","https://www.samsungcareers.com/insight/story","DX·DS 사업부 및 직무로그"),
("SK하이닉스","공식 직무소개·인터뷰","https://talent.skhynix.com/hub/ko/job/introduce","Tech R&D·제조·Infra·Marketing·Staff"),
("LG전자","공식 직무·채용","https://www.lge-recruit.com/","R&D·기계·전기전자·로봇·생산기술"),
("LG전자","공식 채용 YouTube","https://www.youtube.com/@lge-careers","B2B 영업·생산기술·HW R&D·마케팅"),
("LG Careers","그룹 직무 인터뷰","https://careers.lg.com/detail","LG전자·LG에너지솔루션·LG CNS 등"),
("포스코그룹","공식 채용·직무소개","https://www.poscorecruit.com/index.html","생산기술·설비기술·공정기술·AI·제조AI"),
("한화첨단소재","공식 Job & Interview","https://hwam.co.kr/kr/careers.do","구매·원가·생산관리·제품설계·품질·공무·R&D"),
("한화그룹","한화인 직무 인터뷰","https://www.hanwhacorp.co.kr/hanwha/hrmanagement/lifeathanwha.jsp","사업장·직무별 현장 인터뷰"),
("한화생명","공식 직무 인터뷰","https://www.recruit-hanwhalife.com/","계리·투자·디지털금융·영업마케팅·경영지원"),
("현대자동차그룹","공식 제조AI 직무 영상","https://www.youtube.com/watch?v=vJXHtfkIMKI","제조AI기술개발·E-FOREST·Physical AI"),
("LG전자","공식 HW R&D 직무 영상","https://www.youtube.com/watch?v=AGHnmTlmTpA","하드웨어 R&D·핵심 역량·프로젝트"),
("한화생명","공식 계리 직무 영상","https://www.youtube.com/watch?v=YxYWhn8gpGA","계리 부문·핵심 역량·업무 스킬"),
]
COMPANY_JOBS = [
("현대자동차","공정기술","공정·생산기술"),("현대자동차","데이터 사이언티스트·최적화 분석","데이터·AI"),("현대자동차","구매","구매·SCM"),("현대자동차","신차품질","품질·신뢰성"),
("삼성전자","반도체 공정개발","공정·생산기술"),("삼성전자","소자·회로 R&D","연구개발·설계"),("삼성전자","글로벌 제조·인프라","설비·기계"),
("SK하이닉스","제조","공정·생산기술"),("SK하이닉스","Tech R&D·소자","연구개발·설계"),("SK하이닉스","Infra","설비·기계"),
("LG전자","생산기술원·Smart Factory","공정·생산기술"),("LG전자","HW R&D","연구개발·설계"),("LG전자","B2B 영업","영업·마케팅"),
("포스코그룹","생산기술","공정·생산기술"),("포스코그룹","설비기술","설비·기계"),("포스코그룹","공정기술","데이터·AI"),("포스코그룹","제조AI","데이터·AI"),
("한화첨단소재","구매·원가","구매·SCM"),("한화첨단소재","생산관리","공정·생산기술"),("한화첨단소재","공정혁신","데이터·AI"),("한화첨단소재","품질·R&D","품질·신뢰성"),
]
def text_of(row):
    return " ".join(str(row.get(k,"")) for k in ["occupation","professional_persona","skills_and_expertise","skills_and_expertise_list","career_goals_and_ambitions","persona","detailed_persona"])
def classify(row):
    t=text_of(row)
    scores={role:sum(t.count(k) for k in words) for role,words in ROLES.items()}
    return sorted(scores.items(),key=lambda x:x[1],reverse=True)
def score_survey(a):
    keys=["problem","data","field","detail","team","execution"]
    return {r:sum(a[k]*v for k,v in p.items())/sum(p.values()) for r,p in ROLE_PROFILES.items()}

tabs=st.tabs(["대시보드 개요","20대 페르소나 데이터","대기업 직무 온톨로지","개인 진단·직무 매칭","직무 인터뷰 수집","검증·출처"])
with tabs[0]:
    st.subheader("취준생 페르소나 기반 직무 탐색")
    c=st.columns(4)
    c[0].metric("원천 레코드","1,000,000")
    c[1].metric("필터 조건","20~29세")
    c[2].metric("기업 소스",len(SOURCES))
    c[3].metric("직무 대분류",len(ROLES))
    st.markdown("### 분석 파이프라인")
    st.graphviz_chart('digraph{rankdir=LR;node[shape=box,style="rounded,filled",fillcolor="#eaf1f8"];A[label="Nemotron 100만 원천"];B[label="age 20~29 필터"];C[label="페르소나 군집"];D[label="기업 인터뷰·직무기술"];E[label="역량 온톨로지"];F[label="개인 설문"];G[label="직무 적합도·갭"];A->B->C;D->E;C->G;E->G;F->G}')
    st.info("이 시스템은 취업 탐색과 자기이해를 위한 보조 도구입니다. 기업의 실제 채용 합격 가능성이나 인사평가를 예측하지 않습니다.")
    st.markdown("### 현재 검증된 공식 자료")
    st.dataframe(pd.DataFrame(SOURCES,columns=["기업","자료유형","공식 출처","확인된 범위"]),use_container_width=True,hide_index=True)
with tabs[1]:
    st.subheader("Nemotron 20대 표본 추출")
    st.write("연령 필터는 원본 데이터의 age 정수 필드에 서버 측 조건을 적용합니다. 개인정보와 무관한 직무 관련 필드만 화면으로 가져옵니다.")
    n=st.slider("군집 분석 표본 수",100,1000,500,100)
    if st.button("20대 페르소나 불러오기",type="primary"):
        with st.spinner("Hugging Face 원본에서 20~29세 조건으로 표본을 조회합니다..."):
            try:
                df=load_hf_dataset(limit=n)
                st.session_state["cohort"]=df
                st.session_state["cohort_total"]=df.attrs.get("filtered_total",0)
            except Exception as e: st.error(f"조회 실패: {e}")
    if "cohort" in st.session_state:
        df=st.session_state["cohort"]
        st.metric("20대 전체 필터 일치 레코드",f'{st.session_state["cohort_total"]:,}')
        st.caption(f"화면 분석 표본 {len(df):,}건 · 20~29세 · 원천: nvidia/Nemotron-Personas-Korea")
        st.dataframe(df.head(30),use_container_width=True,hide_index=True)
        results=[]
        for _,r in df.iterrows():
            rank=classify(r)
            results.append(rank[0][0] if rank and rank[0][1] else "미분류")
        counts=pd.Series(results).value_counts().rename_axis("추정 직무성향").reset_index(name="표본 수")
        st.bar_chart(counts.set_index("추정 직무성향"))
        st.caption("주의: 키워드 기반 예비 태깅이며, 실제 군집화(K-means/임베딩)나 심리검사 결과가 아닙니다.")
        st.download_button("20대 표본 CSV 다운로드",df.to_csv(index=False).encode("utf-8-sig"),"nemotron_20s_sample.csv","text/csv")
    upload=st.file_uploader("20대 필터 CSV 직접 업로드(선택)",type=["csv"])
    if upload and st.button("업로드 파일 적용"):
        df=load_uploaded_persona_csv(upload);st.session_state["cohort"]=df;st.session_state["cohort_total"]=len(df)
        st.success(f"{len(df):,}건을 적용했습니다.")
with tabs[2]:
    st.subheader("기업 직무 키워드 → 역량 온톨로지")
    for role,words in ROLES.items():
        with st.expander(role):
            st.write("**초기 키워드 사전:**",", ".join(words))
            st.write("**연결 기업자료:** 실제 인터뷰 원문·직무소개에서 추출한 근거 문장을 연결한 뒤 승인 상태를 관리합니다.")
    st.markdown("### 기업 공식 인터뷰·직무 자료")
    for company,kind,url,scope in SOURCES:
        st.markdown(f"- **{company} · {kind}** — {scope}  \n  [공식 자료 열기]({url})")
with tabs[3]:
    st.subheader("개인별 페르소나 진단")
    st.caption("점수는 본인 응답에 따른 자기보고식 탐색 지표입니다. 정답이나 심리검사 진단이 아닙니다.")
    questions=[
    ("problem","문제가 생기면 원인을 구조적으로 파악하고 해결책을 찾는 편이다."),
    ("data","감이나 직관보다 수치·자료·근거를 확인하는 편이다."),
    ("field","현장·설비·제품을 직접 보고 다루는 업무에 흥미가 있다."),
    ("detail","세부 조건과 오류를 꼼꼼하게 확인하는 편이다."),
    ("team","여러 사람의 의견을 조율하고 함께 결과를 만드는 편이다."),
    ("execution","계획을 세우는 것에서 끝나지 않고 직접 실행해 결과를 내는 편이다."),
    ]
    with st.form("persona_survey"):
        answers={}
        for key,q in questions:
            answers[key]=st.slider(q,1,5,3,key="q_"+key)
        interest=st.multiselect("관심 직무 분야",list(ROLES),default=["공정·생산기술","데이터·AI"])
        background=st.text_area("경험·전공·프로젝트 (선택)",placeholder="예: 기계공학, 공정 데이터 분석, 설비 개선 프로젝트")
        submit=st.form_submit_button("나의 페르소나 및 직무 매칭",type="primary")
    if submit:
        scores=score_survey(answers)
        if interest: scores={k:v+(0.5 if k in interest else 0) for k,v in scores.items()}
        ranked=sorted(scores.items(),key=lambda x:x[1],reverse=True)
        company_rank=sorted([(co,job,scores.get(role,0)) for co,job,role in COMPANY_JOBS],key=lambda x:x[2],reverse=True)[:5]
        persona_names={"공정·생산기술":"현장 문제해결형","설비·기계":"실행·기술탐구형","연구개발·설계":"분석·탐구형","품질·신뢰성":"정밀 검증형","구매·SCM":"협상·조율형","데이터·AI":"데이터 분석형","영업·마케팅":"시장·고객 이해형","기획·경영지원":"전략·조정형"}
        st.success("진단 완료: "+persona_names[ranked[0][0]])
        st.metric("1순위 추천 직무",ranked[0][0])
        st.dataframe(pd.DataFrame([{"직무":k,"상대 적합도":round(v/max(scores.values())*100,1)} for k,v in ranked]),use_container_width=True,hide_index=True)
        st.markdown("#### 기업별 세부 직무 추천 TOP 5")
        st.dataframe(pd.DataFrame([{"기업":co,"직무":job,"상대 지수":round(score/max(scores.values())*100,1)} for co,job,score in company_rank]),use_container_width=True,hide_index=True)
        st.markdown("**결과 해석**")
        st.write("이 결과는 응답 패턴과 직무별 초기 역량 가중치를 비교한 상대 순위입니다. 기업별 실제 요구 역량과 인터뷰 문장을 확보하면 가중치를 검증·보정해야 합니다.")
        if background: st.write("입력한 경험:",background)
        st.download_button("진단 결과 다운로드",pd.DataFrame([{"페르소나":persona_names[ranked[0][0]],"추천 직무":k,"점수":v} for k,v in ranked]).to_csv(index=False).encode("utf-8-sig"),"my_career_persona.csv","text/csv")
with tabs[4]:
    st.subheader("직무 인터뷰 수집·키워드 추출")
    st.write("공식 홈페이지와 공식 채용 YouTube를 우선 사용합니다. YouTube Data API는 영상 검색·제목·설명·채널 메타데이터를 가져오며, API만으로 모든 영상의 자막/대본을 읽을 수 있는 것은 아닙니다.")
    st.markdown("#### 공식 자료 카탈로그")
    for company,kind,url,scope in SOURCES: st.markdown(f"- [{company} · {kind}]({url}) — {scope}")
    st.markdown("#### 인터뷰 원문/자막 분석")
    transcript=st.text_area("인터뷰 발언 또는 자막 붙여넣기",height=180,placeholder="직무 인터뷰의 실제 발언을 붙여넣으면 업무활동·역량·행동 키워드로 분류할 수 있습니다.")
    if st.button("키워드 추출",disabled=not transcript.strip()):
        words=re.findall(r"[가-힣A-Za-z0-9]{2,}",transcript)
        freq=pd.Series(words).value_counts().head(30)
        st.dataframe(freq.rename_axis("키워드").reset_index(name="빈도"),use_container_width=True,hide_index=True)
        st.caption("현재 로컬 빈도 기반 추출입니다. Gemini API 연동 시 의미 기반 분류와 근거 문장 요약을 추가할 수 있습니다.")
with tabs[5]:
    st.subheader("검증 기준과 출처")
    st.markdown("""
- Nemotron은 실제 취준생 조사자료가 아니라 **합성 페르소나**입니다.
- 기본 공개판의 age 필드는 20~29세 필터에 사용하며, 이름·성별·건강·소득·가족·주소 필드는 직무 매칭에 사용하지 않습니다.
- 키워드 기반 군집은 초기 탐색용입니다. 최종 군집은 임베딩 + K-means/HDBSCAN 및 군집 안정성 검증이 필요합니다.
- 기업별 역량 점수는 공식 공개 점수가 아닙니다. 인터뷰 근거 문장에 연결된 분석자 추정치로 구분해야 합니다.
- 개인 설문은 자기이해용이며 채용 합격률·성격장애·임상심리 등을 진단하지 않습니다.
""")
    for url in ["https://huggingface.co/datasets/nvidia/Nemotron-Personas-Korea","https://huggingface.co/docs/dataset-viewer/filter","https://talent.hyundai.com/team/introduction.hc","https://talent.skhynix.com/hub/ko/job/introduce","https://www.samsung.com/sec/about-us/careers/job-fields/kr/","https://www.lge-recruit.com/"]:
        st.write(url)
