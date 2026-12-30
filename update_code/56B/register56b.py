"""Links every number in the manuscript text to its evidence, in the order in which it appears.
Spec: 'nb.test.field[.metric]' = ledger; '-…' = sign changed; '>=' or '<=' = printed as a bound; 'C' = design constant or level; 'M:…' = documented source, not recomputed here;
'P:…' = needs the private score archives; anything else is a named function in FN."""
K={}
def k(f,i,start,spec): K[(f,i)]=(start,[x.strip() for x in spec.split(';')])
k('main.tex',0,'\\begin{abstract}','31B.C3.d; 51.N1.d; rev31B; rev51; 54.A1.d; rec cov R_W; rec cov SHAP; rec dep R_W; rec dep SHAP')
f='sec_intro.tex'
k(f,6,'\\item \\textbf{Reference','-31B.C2.d; 31B.C1.d; 31B.C3.d; 51.N1.d; 54.A1.d; lead 54 other')
k(f,7,'\\item \\textbf{Planted','rec cov R_W; rec cov SHAP; rec dep SHAP; rec dep R_W')
k(f,8,'\\item \\textbf{Which','C; 52.A1.d; 52.A2.d; 53.T1.d; 53.T4.d')
k(f,9,'\\item \\textbf{Redundancy','twin missed spearman; twin grouped nl')
k('sec_circularity.tex',9,'Exchangeability','pl33 dep ks precision; chance33')
f='sec_methods.tex'
for i,n in((7,1),(10,1),(12,1),(17,1),(21,1),(22,2),(23,3),(24,10),(25,1),(26,1),(27,12)): k(f,i,'','; '.join(['C']*n))
k(f,13,'\\subsection{Real drift: gas','32B.B3.floor')
k(f,14,'\\subsection{Natural','C; nd small refs; C; C')
sim='M:simulation before PB16, reported in PREREG_33 (not rerun)'
k(f,30,'\\paragraph{Unit of analysis','C; C; '+'; '.join([sim]*3)+'; C; C; C; '+'; '.join([sim]*3))
k(f,31,'\\paragraph{Test, interval','C; C; noncontiguous; C; C; C; C; C')
pw='M:34_power.csv and the pre-registrations (simulation, not rerun)'
k(f,32,'\\paragraph{Floors',f'C; {pw}; C; {pw}; {pw}; C; '+'; '.join([pw]*6))
f='sec_realdrift.tex'
k(f,1,'\\Cref{tab:ledger}','C')
k(f,2,'\\paragraph{Switching','lv 31B W ks; lv 31B W domain_shap; 31B.C2.d; 31B.C2.of; 31B.C2.h; lv 31B own domain_shap; lv 31B own ks; 31B.C1.d; 31B.C1.of; 31B.C1.h; 31B.C3.d; C; 31B.C3.lo; 31B.C3.hi; 31B.C3.h; 31B.C3.d.g; lead 31B W g; lead 31B own g; famgap cicids2017 DDoS; famgap unsw_nb15 Generic')
k(f,3,'\\begin{figure}','rev31B; rev31B g')
k(f,4,'\\paragraph{Is the','rw4000 mean; rw4000 below; C; rwfull mean; rwfull below; C')
k(f,5,'\\paragraph{Other loc','lv 31B W fslnet; 31B.C4.d; 31B.C4.h; 31B.C5.d; 31B.C5.p; 31B.C6.d; 31B.C6.h')
k(f,6,'\\paragraph{Gas','32B.B3.d; 31B.C3.d; 32B.B3.of; 32B.B3.p; 32B.B3.h; 32B.B3.d.g; 32B.B3.of.g; 32B.B2.d; gas min; gas max; 32B.B3.floor')
k(f,7,'\\paragraph{Natural','51.N1.d; C; 51.N1.lo; 51.N1.hi; 51.N1.h; 51.N3.d; 51.N3.of; 51.N3.h; 51.N2.d; 51.N2.of; 51.N2.h; rev51; 51.N1.d.g; lodo51 min; lodo51 max')
k(f,8,'\\paragraph{Changing','31B.C3.d; 54.A1.d; 54.A1.of; C; 54.A1.lo; 54.A1.hi; 54.A1.h; lead 54 other; 54.E1.d; 54.E1.h')
k(f,9,'\\paragraph{A permutation','54.A2.d; 54.A2.h; 54.A2.h.g; lead 54 PIother; leadpos 54 PIother; leadp 54 PIother; stab R_PI_rf; stab R_PI_xgb; stab R_W; chance54; -lead 54 W; gap 51 COND; lead 51 COND; leadp 51 COND; lead 51 COND g')
k(f,10,'\\paragraph{What moves','lv 51 W ks; lv 51 own ks; ksrise 51; lv 31B W ks; lv 31B own ks; ksrise 31B')
f='sec_planted.tex'
k(f,3,'\\begin{figure}','C')
k(f,4,'\\paragraph{Covariate','33.P1.d; C; 33.P1.lo; 33.P1.hi; 33.P1.h; pm P1-xgb d; pm P1-xgb of; pm P1-mlp d; pm P1-mlp of; pm P1-rf d; pm P1-rf of; C; prev 33 0.1 rf; prev 33 0.1 xgb; C; prev 33 0.5 rf; prevneg strict; C; acc 33 0.1; C; acc 33 0.5; 33.S4.d; pl33 cov fslnet precision; pl33 cov ks precision; pl33 cov fslnet twin; pl33 cov ks twin')
k(f,5,'\\begin{table}','C')
k(f,7,'\\paragraph{Dependency','pl33 dep ks precision; chance33; 33.S1.of; 33.S1.d; 33.S1.h; 33.S5.of; 33.S5.d; 33.S5.h; pair precision d; pair precision nz; pair precision h; pair group_precision d; pair group_precision h; pair twin_aware d; pair twin_aware h; pair nl_group_precision d; pair nl_group_precision of; pair nl_group_precision p; pl52 dep fslnet precision; pl52 dep cond_ks precision; pl52 dep fslnet nl_group_precision; pl52 dep cond_ks nl_group_precision')
k(f,8,'\\paragraph{Domain-SHAP','33.P2.d; C; 33.P2.lo; 33.P2.hi; 33.P2.of; 33.P2.h; 33.P2.h.s; 33.P2.h.g; lodo33 P2; pm P2-xgb d; pm P2-xgb p; P2 trees d; P2 trees p; P2 dz; C; C; C; cons P2 29; cons P2 33; C; cons S1 29; cons S1 32A; cons S1 33')
k(f,9,'\\begin{figure}','33.P2.of')
k(f,10,'\\paragraph{Concept','con labelfree min; con labelfree max; chance33; 33.S2.d; 33.S3.d; 33.S3.of; 33.S3.h')
k(f,11,'\\paragraph{Follow-ups: other','52.A1.d; 52.A2.d; 52.A1.h; 53.T1.d; 53.T1.of; 53.T2.d; 53.T2.of; 53.T3.d; 53.T3.of; 53.T3.h; 53.T1.h; U46 min; U46 max; 52.B3.d; 52.B3.h; agree ig perm; 52.B7.d; 52.B7.h')
k(f,12,'\\paragraph{Follow-ups on','52.A3.d; 52.A3.of; 52.A3.h; 52.A3.d.s; 52.A3.h.s; 52.A3.d.g; 52.A3.h.g; -ig cse; 52.A4.d; 52.A4.of; 52.A4.h; C; '+pw+'; 52.A4.lo; 52.A4.hi; 53.U7.d; 53.U7.of; 53.U7.h; 53.U1.d; 53.U2.d; 53.U3.d; 53.U1.h; 53.U2.h; 53.U3.h; at16 ds d; at16 ds of; at16 ds p; 33.P2.d; pl52 dep ks nl_group_precision; pl52 dep random nl_group_precision; pl52 dep cond_ks nl_group_precision; pl52 dep fslnet nl_group_precision')
k(f,13,'\\paragraph{Conditional SHAP','cs cse_cic_ids2018; cs cicids2017; cs unsw_nb15; cs ids; cs others; cs ailerons')
k(f,15,'\\paragraph{The best','rec cov R_W; rec cov SHAP; 55.P1.d; 55.P1.of; 55.P1.h; rec dep R_W; rec dep SHAP; 55.P2.d; 55.P2.of; 55.P2.h; chance55; rec cov R_SHAP_rf; rec dep R_SHAP_rf; miss dep; rec cov PI')
k(f,16,'\\paragraph{Wrong','win cov own wrong; win cov W wrong; 55.P3.d; 55.P3.of; 55.P3.h; win dep W wrong; win dep own wrong; 55.P4.d; 55.P4.of; 55.P4.h; const cov; const dep; const cov; win cov W corr; const dep; win dep own corr; win cov own wrong xgb; win cov own wrong rf')
k(f,17,'\\paragraph{A shared','oo cov d; oo dep d; oo con d; oo cov p; oo dep p; oo con p')
f='sec_redundancy.tex'
k(f,2,'\\paragraph{The intrusion','geo red min; geo red max; geo leak CICIDS2017; geo leak CSE; geo leak UNSW')
k(f,3,'\\paragraph{Redundancy','sweep rf 0; C; sweep rf .99; sweep xgb .99; sweep mlp .99; >=sweep recall')
k(f,5,'\\paragraph{Correlation','twin grouped spearman; twin grouped nl; twin ids max; ts ks d; ts ks p; ts fslnet d; ts random d; ts random p')
k(f,7,'\\paragraph{Whether','33.P3.d; ch spearman_group; ch nl_group; ex spearman_group; ex nl_group; p3 excess d; p3 excess of; p3 excess p; no spearman_group; no nl_group; p3 norm d; p3 norm of; ceil; -p3 excess d; ceil; ch max; C; p3 normflag d; p3 normflag of; ex spearman_group; ex nl_group; np spearman_group; np nl_group')
f='sec_robustness.tex'
k(f,2,'\\paragraph{Leaving','loo floor; 31B.C3.d.g; 31B.C3.h.g; dsgap cicids2017; dsgap cse_cic_ids2018; dsgap unsw_nb15')
prv='P:needs the private score vectors of notebook 54 (checked 29 Dec 2026 with check_unsw.py)'
k(f,3,'\\paragraph{Artefact',f'31B.C3.d; {prv}; 54.A1.d; {prv}; 54.A2.d; {prv}; nounsw own; nounsw other; nounsw PIother')
k(f,4,'\\paragraph{The earlier','gap9 30; gap9 31; <=gap9 change; 31.C2.d; 31.C2.h; rd2 C2 without PortScan')
k(f,6,'\\paragraph{The gap','31B.C3-xgb.d; 31B.C3-xgb.h; 31B.C3-mlp.d; 31B.C3-mlp.h; 31B.C3-rf.d; 31B.C3-rf.h; 51.X2.d; 51.X3.d; 51.X1.d')
k(f,7,'\\paragraph{No neural','neu UNSW earlier; neu CSE earlier; neu CICIDS earlier; C; neu UNSW rd3; neu CSE rd3; neu CICIDS rd3; 31B.C2-mlp.d; 31B.C2-mlp.of; 31B.C2-mlp.p; pm P1-mlp d; 53.T1.d; expl min; expl max; >=expl minmin')
k(f,8,'\\subsection{Scoring','C; lodo33 P2')
k(f,9,'\\subsection{Shift','shift PB3 ahead; shift PB3 .05; C; shift PB3 .5; C; shift PB6 ahead; C; C; shift weak ks; shift weak d; shift PB16 ahead')
k(f,10,'NS16 tests','53.T5.d; 53.T5.of; 53.T5.h; 53.T4.d; 53.T4.of; 53.T4.h; lodo53 T4 n; lodo53 T4 worst; C; C; ns domain_shap; ns ks; ns mlp; ns fslnet; ns cond_ks; 53.U8.d; 53.U8.h; C; nsadd .1; nsadd .25; nsadd .5; nsadd 1; C; C; C; C; C; C; C')
f='sec_discussion.tex'
k(f,8,'\\paragraph{Attempted','M:token cut at the thousands separator (126 of 67,515 is checked in Table 17); att eval; att evalmax; att rwmax; att trainmax; att bg; att expl; dsgap unsw_nb15; dsgap unsw_nb15 g')
k(f,11,'\\paragraph{Attribution',pw+'; agree trees; 52.B7.d')
k(f,120,"\\paragraph{FSL-Net's training",'')
k(f,12,'\\paragraph{Model classes','C; acc 33 0.1; C; C')
k(f,13,'\\paragraph{Generalization',f'C; {pw}; P2 dz')
k(f,17,'\\section{Conclusion}','31B.C3.d; 51.N1.d')
f='sec_appendix.tex'
im='M:implementation setting, from the committed notebook code'
for i,n in((2,2),(3,2),(6,1),(7,8),(8,2),(9,2),(11,1)): k(f,i,'','; '.join([im]*n))
k(f,15,'The count','att gold; att slow')
k(f,19,'\\paragraph{Self','st RandomForest; st XGBoost; st RandomForest perm; st XGBoost perm; stab R_SHAP_rf; stab R_SHAP_xgb; stab R_SHAP_mlp; st ds min; st ds max; st perm min; st perm max; st ks')
k(f,20,'\\paragraph{Explainer','expl min; expl max; >=expl minmin; <=expl diff; expl mlp min; expl mlp max; expl treeperm min; expl treeperm max')
k(f,29,'\\item \\emph{Exact','33.P1.h; M:notebook 33 output with the default method; 33.P2.h; M:notebook 33 output with the default method; M:notebook 31B output with the default method; 31B.C3-mlp.h.g.fp')
k(f,36,'\\item \\emph{Interval','33.P2.lo; 33.P2.hi; 33.P2.lo; P2 old hi')
