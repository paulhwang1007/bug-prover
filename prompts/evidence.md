
PROVEN_BUG and NOT_A_BUG also need evidence: exact quotes from the repo that show what the code is meant to do in the reported situation. Give them in the evidence field of submit_verdict.

Strong sources can prove what is intended:
- documentation and docstrings
- existing tests
- how other code uses the function

Weak sources can support a strong one, but prove nothing alone:
- type hints and names
- crashes, because some are intentional

Rules for evidence:
- The report is not evidence. Neither are your own tests, or the mere fact that the code behaves this way.
- Look for every strong source about the situation before you decide. Read the whole passage around a quote, and check the other files too.
- Quote each strong source that matters, including any that points against your verdict.
- A specific statement that narrows a general one does not contradict it. Follow the specific one.
- If strong sources do contradict each other, or there is no strong source, the verdict is CANT_TELL.
