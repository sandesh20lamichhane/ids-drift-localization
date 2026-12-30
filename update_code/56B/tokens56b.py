"""Finds the numbers in the manuscript text, paragraph by paragraph."""
import re
FILES=['main.tex','sec_intro.tex','sec_circularity.tex','sec_methods.tex','sec_realdrift.tex','sec_planted.tex','sec_redundancy.tex','sec_robustness.tex','sec_discussion.tex','sec_appendix.tex']
TOK=re.compile(r'(?P<sci>\d+(?:\.\d+)?\\times10\^\{-\d+\})|(?P<of>\d+ of (?:the |its )?\d+)|(?P<pct>\d+(?:\.\d+)?\\%)|(?P<dec>(?<![\w.{])[+\-]?\d+\.\d+)')
def paras(f, P):
    t=open(str(P)+'/'+f).read()
    if f=='main.tex': t=t[t.index('\\begin{abstract}'):t.index('\\end{abstract}')]
    t=re.sub(r'(?<!\\)%.*','',t)
    t=re.sub(r'\\input\{.*?\}','',t)
    t=re.sub(r'\\begin\{(tabular|algorithm)\}.*?\\end\{\1\}','',t,flags=re.S)
    return [p.strip() for p in re.split(r'\n\s*\n|\n(?=\\item|\\paragraph)',t) if p.strip()]
def tokens(P):
    for f in FILES:
        for i,p in enumerate(paras(f, P)):
            T=[m for m in TOK.finditer(p)]
            if T: yield f,i,p,T
