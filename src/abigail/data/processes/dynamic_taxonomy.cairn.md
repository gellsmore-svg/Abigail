PLAN dynamic_taxonomy REVISION 1 [STATUS: active]
  REQUEST: Classify things for a purpose, and let the classes change as understanding does.
  TRIGGER: reassessment
  INTENT: Kinds are of use for the purposes they serve, and each says what it is for.
  ASSUMES: consult
  OUTCOMES:
    - Each class says what it is for and what tells its members apart.
    - What fits no class, or several, is said.
  REEVALUATE_WHEN:
    - a thing has no kind
    - a class no longer fits

  PROCESS DynamicTaxonomy (INPUT: things and their present kinds; OUTPUT: classes)
    1. Say what the classification is for, and who uses it.
       PURPOSE: there is no classification apart from a purpose.
       OUTPUT: a purpose
    2. Look at what the things have in common and what tells them apart, borderline cases first.
       PURPOSE: borderline cases show what a class turns on.
       OUTPUT: likenesses and differences
    3. Revise, divide, join or add classes, each with a relationship that says why, and leave earlier ones readable.
       PURPOSE: others may go on using them for another purpose.
       OUTPUT: classes and how they relate
    4. Place the things, in several classes where that is so, and name what does not fit.
       PURPOSE: what does not fit is often what matters most.
       OUTPUT: placings and gaps
