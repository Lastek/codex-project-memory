## Architecture checks

For implementation or design changes, run `python3 -I verification/memory.py plan` at the Git root. Follow `verification/project-memory.md` for affected decisions and new durable constraints, including ones implicit in a fix. Do this proactively. Decide whether each merits a Bend proof, a native check, a note or deferral. For Bend, develop the proof and executable checks against the real implementation in each affected language. Demonstrate a failing implementation-only regression. Keep accepted policies intact unless directed to change them.

Before finishing, run `python3 -I verification/memory.py check` for affected rules, fix in-scope violations and report any gaps. Follow normal command permissions. Leave read-only tasks read-only.
