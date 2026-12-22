# The documentation check's fixture tree

A small copy of the shape of the repository that `contracts/scripts/check_docs.py` reads: a few
documentation sources, their rendered pages and help texts' module, and one tiny file for each
product file the check reads its sentences, codes, cases, states, standings and figures from.

The check passes this tree clean. `python3 contracts/scripts/check_docs.py --self-test` plants
each fault of the check's `PLANTINGS` in memory, one at a time, and confirms the check finds it
under the rule and in the file it names; nothing is ever written here. Every name, address and
sentence in it is made up.

A file here changes only with the check: when a planting's text is no longer found once, the
self-test says so.
