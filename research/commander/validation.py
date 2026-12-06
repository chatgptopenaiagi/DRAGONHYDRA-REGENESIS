import json
def strict_json(text):
    if not isinstance(text,str) or len(text)>2048: raise ValueError("invalid answer size")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d: raise ValueError("duplicate key")
            d[k]=v
        return d
    def reject(_): raise ValueError("nonfinite JSON")
    return json.loads(text,object_pairs_hook=unique,parse_constant=reject)
