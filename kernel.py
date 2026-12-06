"""Independent outcome and time semantics. Values at the adapter boundary are percentages."""
import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key {key}')
        result[key] = value
    return result

def decode(data):
    def invalid(value):
        raise ValueError(f'non-finite JSON number {value}')
    return json.loads(data, object_pairs_hook=unique_object, parse_constant=invalid)

def instant(value):
    t = datetime.fromisoformat(value)
    if t.utcoffset() is None:
        raise ValueError('timestamp needs an offset')
    return t.astimezone(timezone.utc)

def probabilities(pairs, labels, total_tolerance=Decimal('0.15')):
    labels = tuple(labels)
    if not labels or len(set(labels)) != len(labels):
        raise ValueError('invalid domain schema')
    by_label = {}
    for label, raw in pairs:
        if label not in labels or label in by_label:
            raise ValueError(f'unknown or duplicate outcome {label}')
        try:
            p = Decimal(str(raw))
        except (ValueError, InvalidOperation):
            raise ValueError(f'invalid number for {label}') from None
        if not p.is_finite() or not 0 <= p <= 100:
            raise ValueError(f'invalid probability for {label}')
        by_label[label] = p
    if set(by_label) != set(labels):
        raise ValueError('incomplete outcomes')
    if abs(sum(by_label.values()) - 100) > total_tolerance:
        raise ValueError('invalid probability total')
    return by_label

def compare(reference, candidate, labels, tolerance=Decimal('0.05')):
    if reference is None or candidate is None:
        return {'status':'ABSTAINED','reason':'missing comparison evidence'}
    try:
        ref = probabilities(reference, labels)
    except (ValueError, TypeError) as e:
        return {'status':'ABSTAINED','reason':'invalid reference: ' + str(e)}
    try:
        val = probabilities(candidate, labels)
    except (ValueError, TypeError) as e:
        return {'status':'CONTRADICTED','reason':'invalid claim: ' + str(e)}
    differences = {label:{'reference':str(ref[label]),'claim':str(val[label])}
                   for label in labels if abs(ref[label]-val[label]) > tolerance}
    return {'status':'CONTRADICTED' if differences else 'REPRODUCED',
            'reason':'outcome association mismatch' if differences else 'all labeled values agree',
            'reference_total_pct':str(sum(ref.values())), 'claim_total_pct':str(sum(val.values())),
            'differences_pct':differences}

def ledger(revisions):
    """Build a hash chain in actual capture order. Publication dates may be corrected."""
    chain = []
    previous_time = None
    identity = None
    for rev in revisions:
        if not isinstance(rev.get('id'), str) or not rev['id']:
            raise ValueError('missing evidence identity')
        if identity is not None and rev['id'] != identity:
            raise ValueError('a revision chain belongs to one evidence identity')
        identity = rev['id']
        rev = decode(canonical(rev))
        observed = instant(rev['observed_at'])
        instant(rev['source_published_at'])
        if previous_time is not None and observed < previous_time:
            raise ValueError('capture order moved backwards')
        previous_time = observed
        row = dict(evidence=rev, previous=chain[-1]['sha256'] if chain else None)
        chain.append(dict(row, sha256=sha(canonical(row))))
    return chain

def as_of(chain, cutoff, mode='observed'):
    """An explicit retrospective clock assumes public availability at publication."""
    if mode not in ('observed','reconstructed-publication'):
        raise ValueError('unknown clock')
    limit = instant(cutoff)
    if chain != ledger([row['evidence'] for row in chain]):
        raise ValueError('ledger integrity failure')
    eligible = [r for r in chain if instant(r['evidence']['source_published_at']) <= limit
                and (mode=='reconstructed-publication' or instant(r['evidence']['observed_at']) <= limit)]
    if not eligible:
        return None
    # In a reconstruction, an older publication captured later must not displace a newer one.
    if mode == 'reconstructed-publication':
        eligible.sort(key=lambda r:instant(r['evidence']['source_published_at']))
    return eligible[-1]

def training_before(matches, cutoff):
    limit = instant(cutoff)
    eligible = []
    for m in matches:
        event = instant(m['event_at'])
        pub = instant(m['result_published_at'])
        captured = instant(m['result_observed_at'])
        if captured < event:
            raise ValueError('result capture predates its event')
        if pub < event:
            raise ValueError('result predates its event')
        if event < limit and pub <= limit and captured <= limit:
            eligible.append(m)
    return sorted(eligible,key=lambda m:(instant(m['event_at']),m['id']))
