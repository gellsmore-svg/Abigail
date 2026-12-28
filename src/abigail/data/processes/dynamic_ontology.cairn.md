PLAN dynamic_ontology REVISION 1 [STATUS: active]
  REQUEST: Work out what sort of being the things in question have.
  TRIGGER: reassessment
  INTENT: What is said to be is told apart by the way in which it is, for the purposes at hand.
  ASSUMES: consult
  OUTCOMES:
    - For each thing it is said what sort of being it has, in which context, or that this is not known.
    - A way of speaking has not been taken for a claim that something exists.
  REEVALUATE_WHEN:
    - a thing has no kind
    - a dissonance is noticed about what there is

  PROCESS DynamicOntology (INPUT: things; OUTPUT: what sort of being they have)
    1. Gather how each thing is spoken of, by whom and for what.
       PURPOSE: the same word can name a thing, a pattern, a role or a rule.
       OUTPUT: uses
    2. Say what would have to be so for it to exist as spoken of, and what it depends on.
       PURPOSE: being depends on different things for different sorts of thing.
       OUTPUT: conditions
    3. Compare it with things whose sort is clearer, and say where the likeness ends.
       PURPOSE: likeness suggests a sort and does not show it.
       OUTPUT: comparisons
    4. Relate it to a sort in the context where that serves, or say that its sort is not known.
       PURPOSE: an honest gap is better than a made-up kind.
       OUTPUT: relationships to sorts, or gaps
