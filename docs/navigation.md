# Looking around in a mind

What a visual navigator such as Noah would need, and what Abigail already gives. No screen is designed here.

A navigator starts from anything in the mind and asks the same six questions. What is it? Why is it held? Where did it come from? How has it
changed? What is it connected to? What could be looked at next?

| To navigate | Given now, as JSON | Missing |
| --- | --- | --- |
| Memory: claim, inference, question, dissonance | `abigail show KEY`: words, whose, grounds, links, what rests on it, earlier versions, why it was kept, when it is useful | |
| Perspective | `attribution` on each memory | Several people's positions on one thing, side by side |
| Pertinence | `pertinence`, `context`, `useful_when` | Why something came to mind in one turn is shown to the model and not stored |
| Concept and meaning | `ontology-concepts`, `ontology-list`; Mahalath for senses | One identity across Abigail's concepts and Mahalath's senses |
| Enquiry | `enquiry_read` within a session | A command for a person |
| Waiting question | `abigail agenda --item ID` | |
| Scrutiny | The record's key, through `inspect-inquiry` | A plain summary |
| Entity, event, circumstance | Only as words inside memories | Tirzah's entity identities |
| Intention, outcome | SCL's model | A link from a memory to an intention |
| Task, undertaking | | Jethro: `jethro.navigation.v2` |
| Process and its execution | | Deborah and Jethro |

## Rules for the interface

- Every node has an owner, a kind, an identifier and a revision. Each supplier serves its own nodes, and nobody keeps a copy.
- A link says who asserted it, on what grounds, and whether it is current. A guessed link is never drawn like an asserted one.
- Ask for a node and its neighbours, within a limit, and be told when there is more. No call returns the whole mind.
- What is unknown is shown as unknown. Contradictions stay visible. There is no score for coherence or pertinence.
- Reading changes nothing. Correcting and withdrawing go through the commands a person already has.
- Nothing about colour, layout or gestures belongs in a service.

`abigail show` is the first piece. Next come positions side by side, and enquiries for a person to read. Entities wait for Tirzah.
