# Find candidate formulations

```python
from excipio import ExcipioEngine
from excipio.substitution import find_alternatives

with ExcipioEngine.load("excipio_bundle") as engine:
    candidates = find_alternatives(engine, "71297-0010-01", ["propylene glycol"])
    for candidate in candidates:
        print(candidate.product.name, candidate.product.ndcs)
        print(candidate.therapeutic_equivalence)
```

The small public sample bundle may have no matching candidates. The test suite
includes explicit synthetic same-strength cream alternatives to exercise positive
and negative cases without fabricating public formulations.

Candidates must have the exact same complete active UNII set, concentration ratios
with identical units, dosage form, and routes. Different strengths, ointments vs.
creams, unresolved active quantities, ambiguous package links, and incomplete
screening results are excluded. Unit conversion, active-moiety equivalence,
RxCUI crosswalks, and Orange Book AB ratings are not inferred. Ratios such as
1 mg/1 g and 100 mg/100 g match, but 1 mg/g and 0.001 g/g intentionally do not.

No detected allergen match and a matching formulation signature do not prove
clinical interchangeability, current marketing availability, or FDA approval.
A pharmacist must review any proposed substitution and the current full label.
