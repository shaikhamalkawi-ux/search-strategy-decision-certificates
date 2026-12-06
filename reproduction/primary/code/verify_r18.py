# Curated frozen functions, extracted from R19 source. See reference/code_lineage.json.
def direct(S,E,K):
    # Use known counts and unknown exclusive sets, separately from policy state.
    counts={j:sum(K[i] for i in S[j] if i in K) for j in E}
    unknown={j:S[j]-K.keys() for j in E}
    d={(j,h):counts[h]-counts[j]+len(unknown[h]-unknown[j]) for j in E for h in E}
    safe=[j for j in E if d[j,0]<=0];reg={j:max(d[j,h] for h in E) for j in E};j=min(safe,key=lambda j:(reg[j],j));return j,reg[j],d[j,0],safe
