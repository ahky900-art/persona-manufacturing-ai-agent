"""Career-role ontology for entry-level job exploration. Scores are exploratory, not hiring assessments."""
ROLE_DEFINITIONS = {
 "process_production":{"label":"공정·생산기술","focus":"공정 흐름·양산 조건·생산성·공정개선","keywords":["공정","생산","양산","제조","공정개선","수율","작업편성","process","production","manufacturing"]},
 "equipment_mechanical":{"label":"설비·기계","focus":"설비 구조·기계 요소·유지보수·트러블슈팅","keywords":["설비","기계","보전","정비","유지보수","기구","장비","mechanical","equipment","maintenance"]},
 "rd_design":{"label":"연구개발·설계","focus":"기술 탐색·제품/공정 설계·실험·검증","keywords":["연구","개발","설계","실험","검증","소재","회로","제품","R&D","research","design"]},
 "quality_reliability":{"label":"품질·신뢰성","focus":"품질기준·검사·원인분석·신뢰성 향상","keywords":["품질","검사","평가","신뢰성","불량","클레임","원인분석","quality","reliability","inspection"]},
 "procurement_scm":{"label":"구매·SCM","focus":"구매전략·원가·협력사·공급망·물류","keywords":["구매","조달","원가","협력사","공급망","물류","재고","협상","procurement","supply chain"]},
 "data_ai":{"label":"데이터·AI","focus":"데이터 수집·분석·모델링·최적화","keywords":["데이터","분석","AI","인공지능","최적화","알고리즘","통계","자동화","data","analytics","optimization"]},
 "sales_marketing":{"label":"영업·마케팅","focus":"고객·시장 분석·상품기획·브랜드·매출","keywords":["영업","마케팅","고객","시장","브랜드","매출","상품기획","커뮤니케이션","sales","marketing"]},
 "business_planning":{"label":"기획·경영지원","focus":"사업전략·프로젝트·재무·조직 운영","keywords":["전략","기획","재무","인사","조직","사업관리","프로젝트","예산","strategy","planning","finance"]},
}
FIELD_WEIGHTS={"occupation":4,"professional_persona":4,"skills_and_expertise_list":3,"skills_and_expertise":2,"detailed_persona":2,"career_goals_and_ambitions":2,"persona":1}
EXCLUDED_FIELDS=["uuid","first_name","last_name","sex","healthcare_persona","finance_persona","blood_pressure_status","blood_sugar_status","bmi_status","income_bracket","family_type","housing_type","province","district","country"]
